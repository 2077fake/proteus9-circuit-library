"""Environment bootstrap for Proteus 9.1 Circuit Library scripts.

Makes a fresh clone self-sufficient:

* locates (or downloads on demand into ``.cache/atelier-51``) the public
  `2077fake/atelier-51 <https://github.com/2077fake/atelier-51>`_ engine,
  which provides ``pds9_automatic_api`` plus ``mc51_board`` / ``mc51_run``;
* resolves the bundled ``assets/templates/`` blank and master projects, so
  building circuits never depends on the author's private coursework folder;
* reads Proteus ProPilot MCP settings from ``HKCU`` so scripts connect to the
  right port and ``doctor --fix`` can enable the MCP server for newcomers.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
import urllib.request
import winreg
import zipfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
TEMPLATES_DIR = REPO_ROOT / "assets" / "templates"
CACHE_ENGINE_DIR = REPO_ROOT / ".cache" / "atelier-51"
LEGACY_ENGINE_DIR = Path(r"F:\相关项目\数字IC设计\keil-proteus-8051-lab")

ENGINE_GIT_URL = "https://github.com/2077fake/atelier-51.git"
ENGINE_ZIP_URL = "https://codeload.github.com/2077fake/atelier-51/zip/refs/heads/main"

_MCP_REG_KEY = r"Software\Labcenter Electronics\Proteus 9 Professional\PROPILOT\MCP Configuration"


# ---------------------------------------------------------------------------
# Proteus executable + ProPilot MCP settings
# ---------------------------------------------------------------------------


def find_proteus_pds() -> Path | None:
    """Find ``PDS.exe`` via ``PROTEUS_PDS`` env or common install locations."""
    candidates: list[Path] = []
    if os.environ.get("PROTEUS_PDS"):
        candidates.append(Path(os.environ["PROTEUS_PDS"]))
    candidates.append(
        Path(r"C:\Program Files\Labcenter Electronics\Proteus 9 Professional\Bin\PDS.exe")
    )
    for root in (Path(r"C:\Program Files"), Path(r"C:\Program Files (x86)")):
        if root.is_dir():
            for match in sorted(root.glob(r"Labcenter Electronics\Proteus 9*\Bin\PDS.exe")):
                candidates.append(match)
    for path in candidates:
        if path.is_file():
            return path
    return None


def mcp_settings() -> tuple[bool, int]:
    """Return ``(enabled, port)`` for Proteus ProPilot MCP from HKCU (defaults False, 8001)."""
    enabled = False
    port = 8001
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, _MCP_REG_KEY) as key:
            try:
                value, _ = winreg.QueryValueEx(key, "enabled")
                enabled = bool(value) and value not in ("0", "false", "False")
            except FileNotFoundError:
                pass
            try:
                pval, _ = winreg.QueryValueEx(key, "port")
                port = int(pval)
            except (FileNotFoundError, ValueError):
                pass
    except OSError:
        pass
    return enabled, port


def mcp_port() -> int:
    return mcp_settings()[1]


def enable_mcp(port: int = 8001) -> None:
    """Enable Proteus ProPilot MCP in the current user's registry (takes effect on next launch)."""
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, _MCP_REG_KEY) as key:
        winreg.SetValueEx(key, "enabled", 0, winreg.REG_DWORD, 1)
        winreg.SetValueEx(key, "port", 0, winreg.REG_DWORD, int(port))


# ---------------------------------------------------------------------------
# Templates
# ---------------------------------------------------------------------------


def templates() -> tuple[Path, Path]:
    """Return ``(blank_pdsprj, master_pdsprj)``.

    Uses ``MC51_MASTER_DIR`` if explicitly configured with those files, otherwise
    the bundled ``assets/templates/`` copies committed inside this repository.
    """
    custom = os.environ.get("MC51_MASTER_DIR")
    if custom:
        b = Path(custom) / "空白工程.pdsprj"
        m = Path(custom) / "母版.pdsprj"
        if b.is_file() and m.is_file():
            return b, m
    return TEMPLATES_DIR / "blank.pdsprj", TEMPLATES_DIR / "master.pdsprj"


# ---------------------------------------------------------------------------
# Atelier 51 engine discovery & fetch
# ---------------------------------------------------------------------------


def is_engine_root(path: Path) -> bool:
    return (
        (path / "pds9_automatic_api" / "__init__.py").is_file()
        and (path / "scripts" / "mc51_run.py").is_file()
        and (path / "scripts" / "mc51_board.py").is_file()
    )


def find_engine(*, allow_legacy: bool = True) -> Path | None:
    env_root = os.environ.get("ATELIER51_ROOT")
    candidates: list[Path] = []
    if env_root:
        candidates.append(Path(env_root))
    candidates.append(REPO_ROOT.parent / "atelier-51")
    candidates.append(CACHE_ENGINE_DIR)
    for c in candidates:
        if is_engine_root(c):
            return c.resolve()
    # If pds9_automatic_api is already importable, check its parent package layout
    try:
        import importlib.util

        spec = importlib.util.find_spec("pds9_automatic_api")
        if spec and spec.origin:
            root = Path(spec.origin).resolve().parent.parent
            if is_engine_root(root):
                return root
    except Exception:
        pass
    if allow_legacy and is_engine_root(LEGACY_ENGINE_DIR):
        return LEGACY_ENGINE_DIR.resolve()
    return None


def _download_engine_zip(dest: Path) -> None:
    """Download public atelier-51 ZIP via codeload (fallback when git is unavailable)."""
    with tempfile.TemporaryDirectory(prefix="at51_zip_") as tmp:
        zip_path = Path(tmp) / "atelier-51.zip"
        req = urllib.request.Request(
            ENGINE_ZIP_URL, headers={"User-Agent": "proteus9-circuit-library-pipeline"}
        )
        with urllib.request.urlopen(req, timeout=120) as resp:
            zip_path.write_bytes(resp.read())
        with zipfile.ZipFile(zip_path) as zf:
            zf.extractall(tmp)
        roots = [
            p
            for p in Path(tmp).iterdir()
            if p.is_dir() and p.name != zip_path.name and (p / "pds9_automatic_api").is_dir()
        ]
        if not roots:
            raise RuntimeError(f"downloaded atelier-51 zip from {ENGINE_ZIP_URL} has no pds9_automatic_api/")
        shutil.move(str(roots[0]), str(dest))


def fetch_engine(*, verbose: bool = True) -> Path:
    """Clone/download the public engine into ``.cache/atelier-51`` and return its path."""
    CACHE_ENGINE_DIR.parent.mkdir(parents=True, exist_ok=True)
    if verbose:
        print(f"[engine] fetching {ENGINE_GIT_URL} -> {CACHE_ENGINE_DIR}", flush=True)

    git = shutil.which("git")
    tmp_parent = Path(tempfile.mkdtemp(prefix="at51_fetch_", dir=str(CACHE_ENGINE_DIR.parent)))
    staged = tmp_parent / "atelier-51"
    try:
        try:
            # ZIP via codeload needs neither git nor git's HTTPS port; faster & more reliable in CN.
            _download_engine_zip(staged)
        except Exception as zip_exc:
            if verbose:
                print(f"[engine] ZIP download failed ({zip_exc}); trying git clone...", flush=True)
            git = shutil.which("git")
            if not git:
                raise
            proc = subprocess.run(
                [git, "clone", "--depth", "1", ENGINE_GIT_URL, str(staged)],
                capture_output=True,
                text=True,
                timeout=90,
            )
            if proc.returncode != 0:
                raise RuntimeError(f"git clone failed: {proc.stderr.strip()[:300]}") from zip_exc
        if not is_engine_root(staged):
            raise RuntimeError(f"downloaded engine at {staged} is missing required scripts")
        if CACHE_ENGINE_DIR.exists():
            shutil.rmtree(CACHE_ENGINE_DIR, ignore_errors=True)
        shutil.move(str(staged), str(CACHE_ENGINE_DIR))
    finally:
        shutil.rmtree(tmp_parent, ignore_errors=True)
    if verbose:
        print(f"[engine] ready at {CACHE_ENGINE_DIR}", flush=True)
    return CACHE_ENGINE_DIR.resolve()


def ensure_engine(*, fetch: bool = False) -> Path:
    """Resolve engine root, add ``pds9_automatic_api`` + ``scripts`` to ``sys.path``.

    Search order: ``ATELIER51_ROOT`` → sibling ``../atelier-51`` → repo ``.cache`` →
    (when ``fetch=True``) download public repo into ``.cache`` → legacy dev path (only when ``fetch=False``).
    """
    env_root = os.environ.get("ATELIER51_ROOT")
    ordered: list[Path] = []
    if env_root:
        ordered.append(Path(env_root))
    ordered.append(REPO_ROOT.parent / "atelier-51")
    ordered.append(CACHE_ENGINE_DIR)

    root: Path | None = next((p.resolve() for p in ordered if is_engine_root(p)), None)
    if root is None and fetch:
        root = fetch_engine()
    if root is None and not fetch:
        root = find_engine(allow_legacy=True)
    if root is None:
        raise RuntimeError(
            "Atelier 51 engine (pds9_automatic_api) not found. "
            "Run `python scripts/pipeline.py doctor --fix` to auto-download it, "
            "or set ATELIER51_ROOT to an atelier-51 checkout."
        )
    for entry in (str(root), str(root / "scripts")):
        if entry not in sys.path:
            sys.path.insert(0, entry)
    return root


def open_session(project: Path, **kwargs):
    """Open a Proteus 9.1 session with configured executable and MCP port.

    Uses ``pds9_automatic_api.Session`` (requires ``ensure_engine`` to have run).
    """
    ensure_engine(fetch=False)
    from pds9_automatic_api import Session

    exe = kwargs.pop("executable", None) or find_proteus_pds()
    kwargs.setdefault("mcp_port", mcp_port())
    if exe is not None:
        kwargs.setdefault("executable", exe)
    return Session(Path(project), **kwargs)
