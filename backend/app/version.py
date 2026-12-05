"""Centralized application version & copyright loader reading `version.json`.

Any backend module (current or future) can import:
    from app.version import APP_VERSION, COPYRIGHT_INFO, get_version_info
"""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any, Dict

_FALLBACK_DATA: Dict[str, Any] = {
    "name": "Disk Monitor",
    "version": "0.1.6",
    "copyright": {
        "author": "Alex Lignola",
        "year": 2026,
        "notice": "Created by Alex Lignola - © 2026 DISK MONITOR - All rights reserved.",
        "links": [
            {"label": "YouTube — @AngoloInformatico", "url": "https://www.youtube.com/@AngoloInformatico"},
            {"label": "GitHub — AngoloInformatico", "url": "https://github.com/AngoloInformatico"},
            {"label": "GitHub Repositories", "url": "https://github.com/AngoloInformatico?tab=repositories"},
        ],
    },
}


def _find_version_json() -> Path | None:
    candidates: list[Path] = []
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        candidates.append(Path(sys._MEIPASS) / "version.json")
    here = Path(__file__).resolve()
    # backend/app/version.py -> repo root is parent.parent.parent
    candidates.append(here.parent.parent.parent / "version.json")
    candidates.append(here.parent.parent / "version.json")
    candidates.append(Path.cwd() / "version.json")

    for path in candidates:
        if path.is_file():
            return path
    return None


def get_version_info() -> Dict[str, Any]:
    path = _find_version_json()
    if path is not None:
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(data, dict) and data.get("version"):
                return data
        except Exception:
            pass
    return dict(_FALLBACK_DATA)


_INFO = get_version_info()
APP_NAME: str = str(_INFO.get("name", "Disk Monitor"))
APP_VERSION: str = str(_INFO.get("version", "0.1.6"))
COPYRIGHT_INFO: Dict[str, Any] = _INFO.get("copyright", _FALLBACK_DATA["copyright"])
