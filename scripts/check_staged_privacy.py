#!/usr/bin/env python3
"""扫描 git 暂存区（index）中的文本内容是否含隐私/密钥，供 .githooks/pre-commit 调用。

只读取 ``git show :<path>`` 的暂存版本，不受工作区未暂存改动影响。
命中时打印脱敏后的摘要并以非零退出码结束，阻止提交。
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPTS_DIR.parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import privacy  # noqa: E402

EXTRA_NAMES = {"LICENSE", "NOTICE"}


def staged_files() -> list[str]:
    proc = subprocess.run(
        ["git", "-C", str(REPO_ROOT), "diff", "--cached", "--name-only", "--diff-filter=ACM"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if proc.returncode != 0:
        return []
    return [line.strip() for line in proc.stdout.splitlines() if line.strip()]


def main() -> int:
    bad = 0
    for rel in staged_files():
        path = Path(rel)
        if path.suffix.lower() not in privacy.TEXT_SUFFIXES and path.name not in EXTRA_NAMES:
            continue
        blob = subprocess.run(
            ["git", "-C", str(REPO_ROOT), "show", f":{rel}"],
            capture_output=True,
        )
        if blob.returncode != 0:
            continue
        text = blob.stdout.decode("utf-8", errors="replace")
        for kind, snippet in privacy.find_issues(text):
            print(f"[pre-commit] {rel}: [{kind}] {snippet}")
            bad += 1
    if bad:
        print(f"[pre-commit] 隐私扫描未通过（{bad} 项）。请运行 python scripts/pipeline.py sanitize 后重新 git add。")
        return 1
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass
    raise SystemExit(main())
