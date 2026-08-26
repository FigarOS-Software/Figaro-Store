                                                          
from __future__ import annotations

import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Gtk, Adw, Gdk, Pango

from core.i18n import tr

_BADGE_ACCENTS: dict[str, str] = {
    "flatpak": "#3B84F0",
    "xbps": "#3E8E41",
    "apt": "#A3873A",
    "installed": "#4CAF50",
}

def add_css_class(widget: Gtk.Widget, *classes: str) -> Gtk.Widget:
    for c in classes:
        widget.add_css_class(c)
    return widget

class BadgeLabel(Gtk.Label):
\
\
\
\
\
\
       
    def __init__(self, text: str = "", badge_type: str = "installed", tooltip: str = ""):
        super().__init__(label=text or tooltip)
        self.set_xalign(0.5)
        self.add_css_class("badge-label")
        self.add_css_class(f"badge-{badge_type}")
        self._badge_type = badge_type
        if tooltip:
            self.set_tooltip_text(tooltip)
        self.set_ellipsize(Pango.EllipsizeMode.END)

    def set_badge_type(self, badge_type: str) -> None:
        self.remove_css_class(f"badge-{self._badge_type}")
        self._badge_type = badge_type
        self.add_css_class(f"badge-{badge_type}")

class UpdatesBadge(Gtk.Label):
\
                                                                    
    def __init__(self, text: str = ""):
        super().__init__(label=text)
        self.add_css_class("caption-heading")
        self.add_css_class("accent")
        self.set_visible(bool(text))

    def set_count(self, count: int) -> None:
        if count > 0:
            self.set_label(str(count))
            self.set_visible(True)
        else:
            self.set_visible(False)

class ChipButton(Gtk.ToggleButton):
\
\
\
                                   
    def __init__(self, text: str = "", icon_name: str = "", accent: str = ""):
        super().__init__()
        self.add_css_class("pill")
        self.add_css_class("chip-button")

        box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        box.set_halign(Gtk.Align.CENTER)

        if icon_name:
            box.append(Gtk.Image.new_from_icon_name(icon_name))
        elif accent:
            dot = Gtk.DrawingArea()
            dot.set_content_width(10)
            dot.set_content_height(10)
            rgba = Gdk.RGBA()
            rgba.parse(accent)
            dot.set_draw_func(self._draw_dot, rgba)
            box.append(dot)

        if text:
            box.append(Gtk.Label(label=text))

        self.set_child(box)

    @staticmethod
    def _draw_dot(area, cr, width, height, rgba):
        cr.arc(width / 2, height / 2, min(width, height) / 2 - 1, 0, 2 * 3.14159265)
        cr.set_source_rgba(rgba.red, rgba.green, rgba.blue, rgba.alpha)
        cr.fill()

def make_install_button() -> Gtk.Button:
                                                                        
    btn = Gtk.Button(label=tr("install"))
    btn.add_css_class("suggested-action")
    btn.add_css_class("pill")
    btn.set_icon_name("list-add-symbolic")
    return btn

def make_remove_button() -> Gtk.Button:
    btn = Gtk.Button(label=tr("remove"))
    btn.add_css_class("destructive-action")
    btn.add_css_class("pill")
    return btn

def make_update_button() -> Gtk.Button:
    btn = Gtk.Button(label=tr("update"))
    btn.add_css_class("suggested-action")
    btn.add_css_class("pill")
    btn.set_icon_name("software-update-available-symbolic")
    return btn

def make_card(child: Gtk.Widget | None = None) -> Gtk.Box:
\
\
                                                                
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
    box.add_css_class("card")
    if child is not None:
        box.append(child)
    return box

APP_CSS = """
.badge-label {
    padding: 2px 8px;
    border-radius: 6px;
    font-size: 0.78em;
    font-weight: 600;
}
.badge-flatpak {
    background-color: alpha(#3B84F0, 0.16);
    color: #3B84F0;
}
.badge-xbps {
    background-color: alpha(#3E8E41, 0.18);
    color: #3E8E41;
}
.badge-apt {
    background-color: alpha(#A3873A, 0.18);
    color: #A3873A;
}
.badge-installed {
    background-color: alpha(#4CAF50, 0.18);
    color: #26A269;
}
.chip-button {
    font-size: 0.92em;
}
.app-tile {
    padding: 10px;
    border-radius: 12px;
}
.app-tile:hover {
    background-color: alpha(currentColor, 0.06);
}
.featured-card {
    border-radius: 16px;
    padding: 20px;
}
.dim-summary {
    opacity: 0.7;
}
"""

def install_css(display: "Gdk.Display | None" = None) -> None:
                                                                        
    provider = Gtk.CssProvider()
    provider.load_from_string(APP_CSS)
    target = display or Gdk.Display.get_default()
    Gtk.StyleContext.add_provider_for_display(
        target, provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
    )
