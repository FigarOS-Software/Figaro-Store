                                                                 
from __future__ import annotations

from pathlib import Path

import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Gdk", "4.0")
from gi.repository import Gtk, Gdk, GdkPixbuf, Gio

_ROOT = Path(__file__).parent.parent

_APP_ICON_CANDIDATES = [
    _ROOT / "resources" / "figaro-store.svg",
    _ROOT / "figaro-store.svg",
    _ROOT / "icons" / "figaro-store.svg",
    _ROOT / "data" / "figaro-store.svg",
    Path("/usr/share/pixmaps/figaro-store.svg"),
    Path("/usr/share/icons/hicolor/scalable/apps/figaro-store.svg"),
]

_ICON_CACHE: dict[str, "GdkPixbuf.Pixbuf | None"] = {}

def _icon_theme() -> "Gtk.IconTheme":
    display = Gdk.Display.get_default()
    return Gtk.IconTheme.get_for_display(display)

def find_app_icon_path() -> str:
\
                                                                  
    for path in _APP_ICON_CANDIDATES:
        if path.exists() and path.is_file():
            return str(path)
    return ""

def get_app_pixbuf(size: int = 24) -> "GdkPixbuf.Pixbuf | None":
                                                                             
    cache_key = f"app_icon@{size}"
    if cache_key in _ICON_CACHE:
        return _ICON_CACHE[cache_key]

    path = find_app_icon_path()
    if path:
        try:
            pixbuf = GdkPixbuf.Pixbuf.new_from_file_at_size(path, size, size)
            _ICON_CACHE[cache_key] = pixbuf
            return pixbuf
        except Exception:
            pass

    for theme_name in [
        "package-manager",
        "system-software-install",
        "applications-system",
        "figaro-store",
    ]:
        pixbuf = get_theme_pixbuf([theme_name], size)
        if pixbuf is not None:
            _ICON_CACHE[cache_key] = pixbuf
            return pixbuf

    _ICON_CACHE[cache_key] = None
    return None

def get_theme_pixbuf(names: list[str], size: int = 20) -> "GdkPixbuf.Pixbuf | None":
\
\
\
       
    cache_key = f"theme_{','.join(names)}_{size}"
    if cache_key in _ICON_CACHE:
        return _ICON_CACHE[cache_key]

    theme = _icon_theme()
    for name in names:
        if theme.has_icon(name):
            try:
                paintable = theme.lookup_icon(
                    name, None, size, 1,
                    Gtk.TextDirection.NONE, Gtk.IconLookupFlags.PRELOAD,
                )
                if paintable is not None:
                    icon_file = paintable.get_file()
                    if icon_file is not None:
                        pixbuf = GdkPixbuf.Pixbuf.new_from_file_at_size(
                            icon_file.get_path(), size, size
                        )
                        _ICON_CACHE[cache_key] = pixbuf
                        return pixbuf
            except Exception:
                continue

    _ICON_CACHE[cache_key] = None
    return None

def clear_cache() -> None:
                                    
    _ICON_CACHE.clear()
