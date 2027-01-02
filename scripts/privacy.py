#!/usr/bin/env python3
"""隐私体检与脱敏：防止本机用户名、用户目录路径、邮箱与令牌进入公开仓库。

Proteus 的交互仿真日志会记录网表临时文件路径（例如
``C:\\Users\\<本机用户名>\\AppData\\Local\\Temp\\LISA1234.SDF``）。
本模块提供统一的脱敏与扫描逻辑，供 ``pipeline.py`` 的 gate / sanitize /
evidence 以及各批量构建脚本复用：

    python scripts/privacy.py --check        # 扫描 circuits/、site/data/、README.md 等
    python scripts/privacy.py --fix          # 原地脱敏（幂等）

规则（与 atelier-51 ``pds9_automatic_api/redact.py`` 共用同一版本号）：
- ``<盘符>:\\Users\\<用户名>\\AppData\\Local\\Temp\\`` -> ``%TEMP%\\``
- ``<盘符>:\\Users\\<用户名>\\`` / ``<盘符>:/Users/<用户名>/`` -> ``%USERPROFILE%\\``
- ``/home/<用户名>/`` / ``/Users/<用户名>/`` -> ``~/``
- WSL 挂载路径 ``/mnt/c/Users/<用户名>/...`` -> ``%USERPROFILE%/...``（Temp 目录 -> ``%TEMP%/``）
- UNC 路径 ``\\\\server\\Users\\<用户名>\\...`` -> ``%USERPROFILE%\\...``（Temp 目录 -> ``%TEMP%\\``）
- 私钥块、GitHub / AWS / OpenAI 形态令牌直接报错
- 个人邮箱（github noreply 与 example.com 占位除外）直接报错
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent

#: 隐私规则版本号：与 atelier-51 ``pds9_automatic_api.redact.RULES_VERSION`` 保持一致
RULES_VERSION = "1.0.0"

#: 需要扫描/脱敏的文本后缀
TEXT_SUFFIXES = {
    ".log", ".txt", ".sdf", ".a51", ".asm", ".c", ".h", ".inc", ".hex",
    ".json", ".md", ".py", ".yml", ".yaml", ".html", ".js", ".css", ".toml",
    ".cfg", ".ini",
}

#: 路径类规则（只报告，不改名）
_TEMP_DIR_RE = re.compile(r"(?i)\b([A-Z]):\\Users\\[^\\\s'\"<>]+\\AppData\\Local\\Temp\\")
_WIN_PROFILE_BACKSLASH_RE = re.compile(r"(?i)\b([A-Z]):\\Users\\[^\\\s'\"<>]+\\(?!AppData\\Local\\Temp\\)")
_WIN_PROFILE_SLASH_RE = re.compile(r"(?i)\b([A-Z]):/Users/[^/\s'\"<>]+/")
_POSIX_PROFILE_RE = re.compile(r"(?i)(?<![\w.])/(?:home|Users)/[^/\s'\"<>]+/[A-Za-z0-9_.-]")
_WSL_TEMP_RE = re.compile(r"(?i)/mnt/[a-z]/Users/[^/\s'\"<>]+/AppData/Local/Temp/")
_WSL_PROFILE_RE = re.compile(r"(?i)(?<![\w.])/mnt/[a-z]/Users/[^/\s'\"<>]+/(?!AppData/Local/Temp/)")
_UNC_TEMP_RE = re.compile(r"(?i)\\\\[^\\\s'\"<>]+\\Users\\[^\\\s'\"<>]+\\AppData\\Local\\Temp\\")
_UNC_PROFILE_RE = re.compile(
    r"(?i)\\\\[^\\\s'\"<>]+\\Users\\[^\\\s'\"<>]+\\(?!AppData\\Local\\Temp\\)"
)

#: 所有路径类规则（脱敏与检测共用，顺序即优先级）
PATH_RULES = (
    _TEMP_DIR_RE,
    _WIN_PROFILE_BACKSLASH_RE,
    _WIN_PROFILE_SLASH_RE,
    _WSL_TEMP_RE,
    _WSL_PROFILE_RE,
    _UNC_TEMP_RE,
    _UNC_PROFILE_RE,
    _POSIX_PROFILE_RE,
)

_SECRET_PATTERNS = [
    ("private-key", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    ("github-token", re.compile(r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{20,}\b")),
    ("github-pat", re.compile(r"\bgithub_pat_[A-Za-z0-9_]{20,}\b")),
    ("aws-access-key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("api-secret-sk", re.compile(r"\bsk-[A-Za-z0-9]{20,}\b")),
]
_EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
_ALLOWED_EMAIL_RE = re.compile(
    r"(?i)(?:@users\.noreply\.github\.com|@example\.(?:com|org|net)|@noreply\.github\.com)$"
)

#: 扫描仓库时默认跳过的目录
SKIP_DIRS = {
    ".git", ".cache", "out", "node_modules", "__pycache__", ".pytest_cache",
    ".venv", "venv", "downloads",
}


def redact_text(text: str) -> str:
    """把文本里的本机用户目录替换为中性占位符（幂等）。"""
    text = _TEMP_DIR_RE.sub(r"%TEMP%\\", text)
    text = _WIN_PROFILE_BACKSLASH_RE.sub(r"%USERPROFILE%\\", text)
    text = _WIN_PROFILE_SLASH_RE.sub(r"%USERPROFILE%/", text)
    text = _WSL_TEMP_RE.sub("%TEMP%/", text)
    text = _WSL_PROFILE_RE.sub("%USERPROFILE%/", text)
    text = _UNC_TEMP_RE.sub(r"%TEMP%\\", text)
    text = _UNC_PROFILE_RE.sub(r"%USERPROFILE%\\", text)
    text = _POSIX_PROFILE_RE.sub(lambda m: "~/" + m.group(0).split("/", 3)[3], text)
    return text


def find_issues(text: str) -> list[tuple[str, str]]:
    """返回文本中命中的敏感项 ``[(kind, snippet), ...]``（snippet 不泄露完整内容）。"""
    issues: list[tuple[str, str]] = []
    for regex in PATH_RULES:
        for m in regex.finditer(text):
            # 报告里不回显真实用户名：统一显示为脱敏后的占位形态
            issues.append(("local-user-path", redact_text(m.group(0))[:60]))
    for kind, regex in _SECRET_PATTERNS:
        for m in regex.finditer(text):
            issues.append((kind, m.group(0)[:12] + "..."))
    for m in _EMAIL_RE.finditer(text):
        addr = m.group(0)
        if addr.lower() == "git@github.com":  # SSH 远端地址，不是邮箱
            continue
        if not _ALLOWED_EMAIL_RE.search(addr):
            issues.append(("personal-email", addr[:3] + "***" + addr[addr.rfind("@") :]))
    return issues


def iter_text_files(root: Path):
    if root.is_file():
        # 显式指定的单个文件（如 pre-commit 的暂存副本）不按后缀过滤
        yield root
        return
    for path in sorted(root.rglob("*")):
        if not path.is_file():
            continue
        if any(part in SKIP_DIRS for part in path.relative_to(root).parts):
            continue
        if path.suffix.lower() in TEXT_SUFFIXES:
            yield path


def scan_paths(paths: list[Path]) -> list[tuple[Path, str, str]]:
    """扫描给定文件/目录，返回 ``[(path, kind, snippet), ...]``。"""
    findings: list[tuple[Path, str, str]] = []
    for root in paths:
        root = Path(root)
        if not root.exists():
            continue
        for path in iter_text_files(root):
            try:
                text = path.read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
            for kind, snippet in find_issues(text):
                findings.append((path, kind, snippet))
    return findings


def fix_paths(paths: list[Path]) -> int:
    """原地脱敏，返回被修改的文件数。"""
    changed = 0
    for root in paths:
        root = Path(root)
        if not root.exists():
            continue
        for path in iter_text_files(root):
            try:
                raw = path.read_bytes()
                text = raw.decode("utf-8")
            except (OSError, UnicodeDecodeError):
                continue
            new = redact_text(text)
            if new != text:
                path.write_bytes(new.encode("utf-8"))
                changed += 1
    return changed


def default_scan_roots(repo_root: Path = REPO_ROOT) -> list[Path]:
    roots = [
        repo_root / "circuits",
        repo_root / "site" / "data" / "circuits.json",
        repo_root / "site" / "index.html",
        repo_root / "site" / "app.js",
        repo_root / "site" / "styles.css",
        repo_root / "README.md",
        repo_root / "scripts",
        repo_root / ".github",
    ]
    docs = repo_root / "docs"
    if docs.is_dir():
        roots.append(docs)
    hooks = repo_root / ".githooks"
    if hooks.is_dir():
        roots.append(hooks)
    return roots


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="隐私体检与脱敏（本地用户名路径 / 令牌 / 邮箱）")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--check", action="store_true", help="扫描并报告，命中则返回非零退出码")
    group.add_argument("--fix", action="store_true", help="原地脱敏本机用户目录路径（幂等）")
    parser.add_argument("paths", nargs="*", help="要处理的文件或目录（默认：circuits/、site/data/、README.md、scripts/ 等）")
    args = parser.parse_args(argv)

    roots = [Path(p) for p in args.paths] if args.paths else default_scan_roots()

    if args.fix:
        changed = fix_paths(roots)
        print(f"[privacy] 已脱敏 {changed} 个文件")
        remaining = scan_paths(roots)
        for path, kind, snippet in remaining[:30]:
            print(f"  REMAINING {path}: [{kind}] {snippet}")
        return 1 if remaining else 0

    findings = scan_paths(roots)
    for path, kind, snippet in findings[:80]:
        print(f"  HIT {path}: [{kind}] {snippet}")
    if len(findings) > 80:
        print(f"  ... and {len(findings) - 80} more")
    print(f"[privacy] {len(findings)} issue(s) found")
    return 1 if findings else 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass
    raise SystemExit(main())
