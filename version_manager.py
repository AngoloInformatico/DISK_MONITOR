"""Automatic Version Manager for Disk Monitor.

Single source of truth: `version.json` at project root.
- Computes a deterministic SHA-256 hash over all application source files
  (including any new files added in future updates under backend/app,
  backend/agent, frontend/src, etc.).
- If source files changed since `source_hash` in `version.json`, automatically
  increments the patch version (e.g. 0.1.6 -> 0.1.7).
- If source files did NOT change, keeps the exact same version (so rebuilding
  DiskMonitor.exe multiple times without source edits preserves the version).
- Propagates the version to `frontend/package.json` and generates the Windows
  PyInstaller version-info file in `Codex_Work/version_info.txt`.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterable, Tuple

ROOT = Path(__file__).resolve().parent
VERSION_FILE = ROOT / "version.json"
FRONTEND_PACKAGE_JSON = ROOT / "frontend" / "package.json"
README_FILE = ROOT / "README.md"
CODEX_WORK_DIR = ROOT / "Codex_Work"
PYINSTALLER_VERSION_FILE = CODEX_WORK_DIR / "version_info.txt"

DEFAULT_INITIAL_VERSION = "0.1.6"
DEFAULT_COPYRIGHT = {
    "author": "Alex Lignola",
    "year": 2026,
    "notice": "Created by Alex Lignola - © 2026 DISK MONITOR - All rights reserved.",
    "links": [
        {
            "label": "YouTube — @AngoloInformatico",
            "url": "https://www.youtube.com/@AngoloInformatico",
        },
        {
            "label": "GitHub — AngoloInformatico",
            "url": "https://github.com/AngoloInformatico",
        },
        {
            "label": "GitHub Repositories",
            "url": "https://github.com/AngoloInformatico?tab=repositories",
        },
    ],
}

TRACKED_DIRS = (
    ROOT / "backend" / "app",
    ROOT / "backend" / "agent",
    ROOT / "frontend" / "src",
)
TRACKED_FILES = (
    ROOT / "desktop_launcher.py",
    ROOT / "backend" / "requirements.txt",
    ROOT / "frontend" / "index.html",
    ROOT / "frontend" / "vite.config.ts",
)
TRACKED_EXTENSIONS = {".py", ".ts", ".tsx", ".js", ".jsx", ".css", ".html", ".json", ".txt"}
IGNORED_DIR_NAMES = {"__pycache__", "node_modules", "dist", "build", ".venv", ".git", "Codex_Work"}


def _iter_source_files() -> Iterable[Path]:
    seen: set[Path] = set()
    files: list[Path] = []

    for f in TRACKED_FILES:
        if f.is_file():
            resolved = f.resolve()
            if resolved not in seen:
                seen.add(resolved)
                files.append(resolved)

    for directory in TRACKED_DIRS:
        if not directory.is_dir():
            continue
        for p in directory.rglob("*"):
            if not p.is_file():
                continue
            if any(part in IGNORED_DIR_NAMES for part in p.parts):
                continue
            if p.suffix.lower() not in TRACKED_EXTENSIONS:
                continue
            resolved = p.resolve()
            if resolved not in seen:
                seen.add(resolved)
                files.append(resolved)

    files.sort(key=lambda x: str(x.relative_to(ROOT)).replace("\\", "/"))
    return files


def compute_source_hash() -> str:
    hasher = hashlib.sha256()
    for path in _iter_source_files():
        rel = str(path.relative_to(ROOT)).replace("\\", "/")
        hasher.update(rel.encode("utf-8"))
        hasher.update(b"\0")
        # Normalize CRLF -> LF so hash is stable across OSes
        data = path.read_bytes().replace(b"\r\n", b"\n")
        hasher.update(data)
        hasher.update(b"\0")
    return hasher.hexdigest()


def parse_semver(version_str: str) -> Tuple[int, int, int]:
    parts = [int(p) for p in version_str.strip().split(".")[:3]]
    while len(parts) < 3:
        parts.append(0)
    return parts[0], parts[1], parts[2]


def bump_patch(version_str: str) -> str:
    major, minor, patch = parse_semver(version_str)
    return f"{major}.{minor}.{patch + 1}"


def load_version_data() -> Dict[str, Any]:
    if VERSION_FILE.is_file():
        data = json.loads(VERSION_FILE.read_text(encoding="utf-8"))
    else:
        data = {
            "name": "Disk Monitor",
            "version": DEFAULT_INITIAL_VERSION,
            "source_hash": "",
            "updated_at": "",
            "copyright": DEFAULT_COPYRIGHT,
        }
    if "copyright" not in data:
        data["copyright"] = DEFAULT_COPYRIGHT
    if "version" not in data or not data["version"]:
        data["version"] = DEFAULT_INITIAL_VERSION
    return data


def save_version_data(data: Dict[str, Any]) -> None:
    VERSION_FILE.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def propagate_to_frontend_package(version: str) -> None:
    if not FRONTEND_PACKAGE_JSON.is_file():
        return
    pkg = json.loads(FRONTEND_PACKAGE_JSON.read_text(encoding="utf-8"))
    if pkg.get("version") != version:
        pkg["version"] = version
        FRONTEND_PACKAGE_JSON.write_text(
            json.dumps(pkg, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )


def propagate_to_readme(version: str) -> None:
    if not README_FILE.is_file():
        return
    text = README_FILE.read_text(encoding="utf-8")
    updated = re.sub(
        r"(https://img\.shields\.io/badge/Version-v)[0-9]+\.[0-9]+\.[0-9]+(-[a-zA-Z0-9]+)",
        rf"\g<1>{version}\g<2>",
        text,
    )
    if updated != text:
        README_FILE.write_text(updated, encoding="utf-8")


def write_pyinstaller_version_file(data: Dict[str, Any]) -> Path:
    CODEX_WORK_DIR.mkdir(parents=True, exist_ok=True)
    version = str(data.get("version", DEFAULT_INITIAL_VERSION))
    major, minor, patch = parse_semver(version)
    notice = str(data.get("copyright", {}).get("notice", DEFAULT_COPYRIGHT["notice"]))
    author = str(data.get("copyright", {}).get("author", DEFAULT_COPYRIGHT["author"]))
    app_name = str(data.get("name", "Disk Monitor"))

    content = f"""# UTF-8
# Auto-generated from version.json by version_manager.py
VSVersionInfo(
  ffi=FixedFileInfo(
    filevers=({major}, {minor}, {patch}, 0),
    prodvers=({major}, {minor}, {patch}, 0),
    mask=0x3f,
    flags=0x0,
    OS=0x40004,
    fileType=0x1,
    subtype=0x0,
    date=(0, 0)
  ),
  kids=[
    StringFileInfo(
      [
        StringTable(
          u'040904B0',
          [
            StringStruct(u'CompanyName', u'{author}'),
            StringStruct(u'FileDescription', u'{app_name} — Storage & S.M.A.R.T. Diagnostics'),
            StringStruct(u'FileVersion', u'{version}.0'),
            StringStruct(u'InternalName', u'DiskMonitor'),
            StringStruct(u'LegalCopyright', u'{notice}'),
            StringStruct(u'OriginalFilename', u'DiskMonitor.exe'),
            StringStruct(u'ProductName', u'{app_name}'),
            StringStruct(u'ProductVersion', u'{version}')
          ]
        )
      ]
    ),
    VarFileInfo([VarStruct(u'Translation', [1033, 1200])])
  ]
)
"""
    PYINSTALLER_VERSION_FILE.write_text(content, encoding="utf-8")
    return PYINSTALLER_VERSION_FILE


def sync_version(init_version: str | None = None, force_bump: bool = False) -> Tuple[str, bool]:
    """Check source hash, auto-bump patch if sources changed, and propagate everywhere.

    Returns `(version, bumped)`.
    """
    data = load_version_data()
    current_hash = compute_source_hash()
    old_hash = str(data.get("source_hash") or "")
    current_version = str(data.get("version") or DEFAULT_INITIAL_VERSION)
    bumped = False

    if init_version is not None:
        current_version = init_version.strip()
        data["version"] = current_version
        data["source_hash"] = current_hash
        data["updated_at"] = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
        save_version_data(data)
    elif force_bump or (old_hash and old_hash != current_hash):
        current_version = bump_patch(current_version)
        data["version"] = current_version
        data["source_hash"] = current_hash
        data["updated_at"] = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
        save_version_data(data)
        bumped = True
    elif not old_hash:
        data["source_hash"] = current_hash
        data["updated_at"] = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
        save_version_data(data)

    propagate_to_frontend_package(current_version)
    propagate_to_readme(current_version)
    write_pyinstaller_version_file(data)
    return current_version, bumped


def main() -> None:
    parser = argparse.ArgumentParser(description="Disk Monitor Version Manager")
    parser.add_argument("--init", dest="init_version", help="Set exact version and record current source hash.")
    parser.add_argument("--bump", action="store_true", help="Force increment of patch version.")
    parser.add_argument("--check", action="store_true", help="Only print current version and change status.")
    args = parser.parse_args()

    if args.check:
        data = load_version_data()
        current_hash = compute_source_hash()
        changed = bool(data.get("source_hash")) and data.get("source_hash") != current_hash
        print(f"version={data.get('version')} changed={changed}")
        return

    version, bumped = sync_version(init_version=args.init_version, force_bump=args.bump)
    status = "AVANZATA" if bumped else "INVARIATA"
    print(f"[VERSION] {status}: v{version}")


if __name__ == "__main__":
    main()
