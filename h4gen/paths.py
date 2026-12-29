"""Application data locations and small JSON persistence helpers."""

from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path


def app_data_dir() -> str:
    override = os.environ.get("H4GEN_DATA_DIR")
    if override:
        return str(Path(override))
    if sys.platform == "win32":
        base = os.environ.get("LOCALAPPDATA") or os.environ.get("APPDATA")
        if base:
            return str(Path(base) / "h4gen")
        return str(Path.home() / "AppData" / "Local" / "h4gen")
    return str(Path.home() / ".local" / "share" / "h4gen")


def system_language() -> str:
    """The language of a first start, as the installer picks it: Polish on a Polish Windows, else English."""
    if sys.platform == "win32":
        import ctypes
        polish = ctypes.windll.kernel32.GetUserDefaultUILanguage() & 0x3FF == 0x15
    else:
        polish = os.environ.get("LANG", "").startswith("pl")
    return "pl" if polish else "en"


def settings_path() -> str:
    return str(Path(app_data_dir()) / "settings.json")


def load_json(path: str, default):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except Exception:
        return default


def save_json(path: str, data) -> None:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def normalize_path(path: str | os.PathLike | None) -> str:
    """Return a platform-native path string (backslashes on Windows)."""
    if not path:
        return ""
    return os.path.normpath(os.fspath(path))


def sanitize_filename(name: str, fallback: str = "map") -> str:
    name = (name or "").strip()
    name = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", name)
    name = re.sub(r"\s+", " ", name).strip(" .")
    return name[:120] or fallback
