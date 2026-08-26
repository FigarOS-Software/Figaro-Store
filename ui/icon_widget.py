                                                  
from __future__ import annotations

import os
import math
import hashlib
import threading
from pathlib import Path

import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Gdk", "4.0")
from gi.repository import Gtk, Gdk, GdkPixbuf, GLib

_GRADIENTS = [
    ("#7C3AED", "#A78BFA"),
    ("#0E7490", "#38BDF8"),
    ("#065F46", "#34D399"),
    ("#92400E", "#FCD34D"),
    ("#9D174D", "#F472B6"),
    ("#1E3A8A", "#60A5FA"),
    ("#4C1D95", "#C084FC"),
    ("#7F1D1D", "#FCA5A5"),
    ("#134E4A", "#5EEAD4"),
    ("#1E1B4B", "#818CF8"),
]

_GENERIC_ICON_NAMES = [
    "package-x-generic",
    "applications-other",
    "application-default-icon",
    "application-x-executable",
]

_ICON_ID_OVERRIDES: dict[str, str] = {
    "com.obsproject.Studio": "obs",
}

def _icon_name_candidates(name: str) -> list[str]:
\
\
\
\
                                                               
    if not name:
        return []
    candidates = [name]
    override = _ICON_ID_OVERRIDES.get(name)
    if override and override not in candidates:
        candidates.append(override)
    if "." in name:
        last = name.rsplit(".", 1)[-1]
        if last:
            if last not in candidates:
                candidates.append(last)
            if last.lower() not in candidates:
                candidates.append(last.lower())
    return candidates

_CACHE_DIR = Path(os.path.expanduser("~/.cache/figaro-store/icons"))

_ICON_CACHE: dict[str, "GdkPixbuf.Pixbuf | None"] = {}

def _icon_theme_for_widget(widget: Gtk.Widget) -> "Gtk.IconTheme | None":
    display = widget.get_display() if widget.get_display() else Gdk.Display.get_default()
    if display is None:
        return None
    return Gtk.IconTheme.get_for_display(display)

def _color_for_name(name: str) -> tuple[str, str]:
    total = sum(ord(c) for c in name)
    return _GRADIENTS[total % len(_GRADIENTS)]

def _cache_path_for_url(url: str) -> Path:
                                                     
    digest = hashlib.md5(url.encode()).hexdigest()
    return _CACHE_DIR / f"{digest}.png"

def _hex_to_rgb01(hexcode: str) -> tuple[float, float, float]:
    hexcode = hexcode.lstrip("#")
    r = int(hexcode[0:2], 16) / 255.0
    g = int(hexcode[2:4], 16) / 255.0
    b = int(hexcode[4:6], 16) / 255.0
    return r, g, b

class AppIconWidget(Gtk.DrawingArea):
\
\
\
\
\
\
\
\
\
\
\
\
       
    __gtype_name__ = "AppIconWidget"

    def __init__(
        self,
        app_name: str,
        icon_name: str = "",
        icon_url: str = "",
        size: int = 48,
        radius: int = 12,
        fallback_icon_name: str = "",
    ):
        super().__init__()
        self._app_name = app_name
        self._icon_name = icon_name
        self._icon_url = icon_url
        self._size = size
        self._radius = radius
        self._fallback_icon_name = fallback_icon_name

        self._pixbuf: "GdkPixbuf.Pixbuf | None" = None                          
        self._dl_thread: threading.Thread | None = None

        self.set_content_width(size)
        self.set_content_height(size)
        self.set_size_request(size, size)
        self.set_halign(Gtk.Align.CENTER)
        self.set_valign(Gtk.Align.CENTER)
        self.set_draw_func(self._on_draw, None)

        GLib.idle_add(self._load_icon)

    def _load_icon(self) -> bool:
        try:
            self._do_load_icon()
        except Exception:
            import sys, traceback
            print(f"[icon_widget] EXCEPTION loading icon for {self._app_name!r} "
                  f"(icon_name={self._icon_name!r}, icon_url={self._icon_url!r}):", file=sys.stderr, flush=True)
            traceback.print_exc()
        return GLib.SOURCE_REMOVE

    def _do_load_icon(self):
        size = self._size
        theme = _icon_theme_for_widget(self)
        if theme is None:
            return

        if self._icon_name:
            for candidate in _icon_name_candidates(self._icon_name):
                pixbuf = self._resolve_theme_icon(theme, candidate, size)
                if pixbuf is not None:
                    self._set_pixbuf(pixbuf)
                    return

        has_fallback = False
        if self._fallback_icon_name:
            pixbuf = self._resolve_theme_icon(theme, self._fallback_icon_name, size)
            if pixbuf is not None:
                self._set_pixbuf(pixbuf)
                has_fallback = True
                if not self._icon_url:
                    return
                                                                         
        if self._icon_url:
            cache_path = _cache_path_for_url(self._icon_url)
            if cache_path.exists():
                try:
                    pixbuf = GdkPixbuf.Pixbuf.new_from_file_at_scale(
                        str(cache_path), size, size, False
                    )
                    self._set_pixbuf(pixbuf)
                    return
                except Exception:
                    pass
                                                                       
            self._start_download(cache_path)
            if not has_fallback:
                for generic in _GENERIC_ICON_NAMES:
                    pixbuf = self._resolve_theme_icon(theme, generic, size)
                    if pixbuf is not None:
                        self._set_pixbuf(pixbuf)
                        return
            return

        for generic in _GENERIC_ICON_NAMES:
            pixbuf = self._resolve_theme_icon(theme, generic, size)
            if pixbuf is not None:
                self._set_pixbuf(pixbuf)
                return

    def _resolve_theme_icon(self, theme: "Gtk.IconTheme", name: str, size: int) -> "GdkPixbuf.Pixbuf | None":
        cache_key = f"{name}@{size}"
        if cache_key in _ICON_CACHE:
            return _ICON_CACHE[cache_key]

        if not theme.has_icon(name):
            _ICON_CACHE[cache_key] = None
            return None

        try:
            scale = self.get_scale_factor() or 1
            paintable = theme.lookup_icon(
                name, None, size, scale,
                Gtk.TextDirection.NONE, Gtk.IconLookupFlags.PRELOAD,
            )
            if paintable is None:
                _ICON_CACHE[cache_key] = None
                return None
            icon_file = paintable.get_file()
            if icon_file is None:
                _ICON_CACHE[cache_key] = None
                return None
            pixbuf = GdkPixbuf.Pixbuf.new_from_file_at_scale(
                icon_file.get_path(), size, size, False
            )
            _ICON_CACHE[cache_key] = pixbuf
            return pixbuf
        except Exception:
            _ICON_CACHE[cache_key] = None
            return None

    def _start_download(self, dest: Path):
        if self._dl_thread is not None:
            return

        def _worker():
            try:
                from urllib.request import urlopen, Request
                req = Request(self._icon_url, headers={"User-Agent": "Figaro-Store/1.0"})
                with urlopen(req, timeout=8) as resp:
                    data = resp.read()
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(data)
                GLib.idle_add(self._on_download_done, str(dest))
            except Exception:
                pass

        self._dl_thread = threading.Thread(target=_worker, daemon=True)
        self._dl_thread.start()

    def _on_download_done(self, path: str) -> bool:
        try:
            pixbuf = GdkPixbuf.Pixbuf.new_from_file_at_scale(path, self._size, self._size, False)
            self._set_pixbuf(pixbuf)
        except Exception:
            pass
        return GLib.SOURCE_REMOVE

    def _set_pixbuf(self, pixbuf: "GdkPixbuf.Pixbuf"):
        self._pixbuf = pixbuf
        self.queue_draw()

    def _on_draw(self, area, cr, width, height, _data):
        s = min(width, height) if width and height else self._size
        r = min(self._radius, s / 2)

        cr.new_sub_path()
        cr.arc(width - r, r, r, -math.pi / 2, 0)
        cr.arc(width - r, height - r, r, 0, math.pi / 2)
        cr.arc(r, height - r, r, math.pi / 2, math.pi)
        cr.arc(r, r, r, math.pi, 3 * math.pi / 2)
        cr.close_path()
        cr.clip()

        if self._pixbuf is not None:
            Gdk.cairo_set_source_pixbuf(cr, self._pixbuf, 0, 0)
            cr.paint()
        else:
            self._draw_gradient_fallback(cr, width, height)

    def _draw_gradient_fallback(self, cr, width, height):
        c1_hex, c2_hex = _color_for_name(self._app_name)
        r1, g1, b1 = _hex_to_rgb01(c1_hex)
        r2, g2, b2 = _hex_to_rgb01(c2_hex)

        gradient = __import__("cairo").LinearGradient(0, 0, width, height)
        gradient.add_color_stop_rgb(0.0, r1, g1, b1)
        gradient.add_color_stop_rgb(1.0, r2, g2, b2)
        cr.set_source(gradient)
        cr.paint()

        initial = (self._app_name[0] if self._app_name else "?").upper()
        cr.set_source_rgba(1, 1, 1, 0.86)
        cr.select_font_face("sans-serif", 0, 1)                             
        font_size = max(10, int(min(width, height) * 0.42))
        cr.set_font_size(font_size)
        extents = cr.text_extents(initial)
        x = (width - extents.width) / 2 - extents.x_bearing
        y = (height - extents.height) / 2 - extents.y_bearing
        cr.move_to(x, y)
        cr.show_text(initial)

    def set_package(self, app_name: str, icon_name: str = "", icon_url: str = "",
                     fallback_icon_name: str = ""):
        self._app_name = app_name
        self._icon_name = icon_name
        self._icon_url = icon_url
        self._fallback_icon_name = fallback_icon_name
        self._pixbuf = None
        self._dl_thread = None
        self.queue_draw()
        GLib.idle_add(self._load_icon)
