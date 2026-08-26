                                                           
from __future__ import annotations

import threading
from typing import List

import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Gtk, Adw, GLib, GObject, Pango

from backend.models import Package
from .icon_widget import AppIconWidget
from .native_widgets import BadgeLabel

from core.i18n import tr, tr_category, get_current_language

def _has_translation(key: str) -> bool:
    try:
        value = tr(key)
        return bool(value) and value != key
    except Exception:
        return False

def _pkg_fallback_icon(pkg: Package) -> str:
                                                                        
    for tag in pkg.tags:
        if tag.startswith("_category_icon:"):
            return tag[len("_category_icon:"):]
    return ""

CATEGORIES = [
    "All", "Internet", "Multimedia", "Graphics", "Games",
    "Development", "Utilities", "Science", "System", "Education",
]

CATEGORY_META: dict[str, tuple[str, str]] = {
    "All":         ("view-grid-symbolic",     "#8AAB4A"),                 
    "Internet":    ("network-wireless-symbolic",     "#3B82F6"),
    "Multimedia":  ("multimedia-player-symbolic",     "#A855F7"),
    "Graphics":    ("applications-graphics-symbolic", "#EC4899"),
    "Games":       ("applications-games-symbolic",    "#EF4444"),
    "Development": ("utilities-terminal-symbolic",    "#06B6D4"),
    "Utilities":   ("applications-utilities-symbolic","#F59E0B"),
    "Science":     ("applications-science-symbolic",  "#10B981"),
    "System":      ("applications-system-symbolic",   "#6366F1"),
    "Education":   ("applications-education-symbolic","#F97316"),
}

_POPULAR_APPS_LIMIT = 30

class AppCard(Gtk.Button):
\
\
\
\
\
       
    __gtype_name__ = "AppCard"

    def __init__(self, pkg: Package):
        super().__init__()
        self.pkg = pkg
        self.add_css_class("flat")
        self.add_css_class("app-tile")
        self.set_has_frame(False)

        outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        outer.set_size_request(-1, 148)

        top = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        icon = AppIconWidget(
            pkg.name, icon_name=pkg.icon_name, icon_url=pkg.icon_url,
            size=40, radius=10,
            fallback_icon_name=_pkg_fallback_icon(pkg),
        )
        top.append(icon)

        spacer = Gtk.Box()
        spacer.set_hexpand(True)
        top.append(spacer)

        badge_type = pkg.badge_css_class
        top.append(BadgeLabel(pkg.source_label, badge_type))
        outer.append(top)

        name_lbl = Gtk.Label(label=pkg.name)
        name_lbl.set_xalign(0)
        name_lbl.set_wrap(True)
        name_lbl.set_lines(1)
        name_lbl.set_ellipsize(Pango.EllipsizeMode.END)
        name_lbl.add_css_class("heading")
        outer.append(name_lbl)

        desc_lbl = Gtk.Label(label=pkg.summary)
        desc_lbl.set_xalign(0)
        desc_lbl.set_wrap(True)
        desc_lbl.set_lines(2)
        desc_lbl.set_ellipsize(Pango.EllipsizeMode.END)
        desc_lbl.set_vexpand(True)
        desc_lbl.set_yalign(0)
        desc_lbl.add_css_class("caption")
        desc_lbl.add_css_class("dim-summary")
        outer.append(desc_lbl)

        meta_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        if pkg.version:
            ver_lbl = Gtk.Label(label=f"v{pkg.version}")
            ver_lbl.add_css_class("caption")
            ver_lbl.add_css_class("dim-label")
            meta_row.append(ver_lbl)
        if pkg.size_bytes > 0:
            size_lbl = Gtk.Label(label=pkg.size_str)
            size_lbl.add_css_class("caption")
            size_lbl.add_css_class("dim-label")
            meta_row.append(size_lbl)
        meta_spacer = Gtk.Box()
        meta_spacer.set_hexpand(True)
        meta_row.append(meta_spacer)
        if pkg.is_installed:
            meta_row.append(BadgeLabel(tr("badge_installed"), "installed"))
        outer.append(meta_row)

        self.set_child(outer)

class FeaturedBanner(Gtk.Button):
    __gtype_name__ = "FeaturedBanner"

    def __init__(self, pkg: Package):
        super().__init__()
        self.pkg = pkg
        self.add_css_class("card")
        self.add_css_class("featured-card")
        self.set_has_frame(False)

        row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=16)

        icon = AppIconWidget(
            pkg.name, icon_name=pkg.icon_name, icon_url=pkg.icon_url,
            size=72, radius=16,
            fallback_icon_name=_pkg_fallback_icon(pkg),
        )
        row.append(icon)

        text_col = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        text_col.set_valign(Gtk.Align.CENTER)
        text_col.set_hexpand(True)

        name_lbl = Gtk.Label(label=pkg.name)
        name_lbl.set_xalign(0)
        name_lbl.add_css_class("title-2")
        text_col.append(name_lbl)

        desc_lbl = Gtk.Label(label=pkg.summary)
        desc_lbl.set_xalign(0)
        desc_lbl.set_wrap(True)
        desc_lbl.set_lines(2)
        desc_lbl.set_ellipsize(Pango.EllipsizeMode.END)
        desc_lbl.add_css_class("dim-summary")
        text_col.append(desc_lbl)

        badge_type = pkg.badge_css_class
        badge_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        badge_row.append(BadgeLabel(pkg.source_label, badge_type))
        if pkg.is_installed:
            badge_row.append(BadgeLabel(tr("badge_installed"), "installed"))
        text_col.append(badge_row)

        row.append(text_col)
        self.set_child(row)

class HomePage(Gtk.Box):
\
\
\
\
\
\
       
    __gtype_name__ = "HomePage"

    __gsignals__ = {
        "app-selected": (GObject.SignalFlags.RUN_FIRST, None, (object,)),
    }

    def __init__(self):
        super().__init__(orientation=Gtk.Orientation.VERTICAL)

        self._all_packages: List[Package] = []
        self._active_category = "All"
        self._loaded = False

        self._scroller = Gtk.ScrolledWindow()
        self._scroller.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        self._scroller.set_vexpand(True)
        self.append(self._scroller)

        self._clamp = Adw.Clamp()
        self._clamp.set_maximum_size(1100)
        self._clamp.set_margin_top(16)
        self._clamp.set_margin_bottom(24)
        self._clamp.set_margin_start(16)
        self._clamp.set_margin_end(16)
        self._scroller.set_child(self._clamp)

        self._content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=20)
        self._clamp.set_child(self._content)

        self._status = Adw.StatusPage()
        self._status.set_title(tr("loading_catalog"))
        self._status.set_description(tr("loading_preparing"))
        spinner = Gtk.Spinner()
        spinner.set_spinning(True)
        spinner.set_size_request(32, 32)
        self._status.set_child(spinner)
        self._content.append(self._status)

        GLib.idle_add(self._start_loading)

    def _start_loading(self) -> bool:
        thread = threading.Thread(target=self._load_worker, daemon=True)
        thread.start()

        def _watchdog():
            if not self._loaded:
                self._loaded = True
                GLib.idle_add(
                    self._on_load_error,
                    tr("catalog_load_timeout") if _has_translation("catalog_load_timeout")
                    else "Timeout: la carga del catálogo tardó demasiado."
                )
            return GLib.SOURCE_REMOVE

        GLib.timeout_add_seconds(45, _watchdog)
        return GLib.SOURCE_REMOVE

    def _load_worker(self):
        from core.catalog import load_catalog, load_featured, enrich_with_installed_status
        try:
            lang = get_current_language()
            packages = load_catalog(lang)
            packages = enrich_with_installed_status(packages)
            featured = load_featured(lang)
            featured = enrich_with_installed_status(featured)
        except Exception as exc:
            import traceback
            traceback.print_exc()
            if not self._loaded:
                GLib.idle_add(self._on_load_error, str(exc))
            return
        if not self._loaded:
            GLib.idle_add(self._on_loaded, packages, featured)

    def _on_load_error(self, message: str) -> bool:
        self._loaded = True
        self._all_packages = []
        self._featured = []
        child = self._content.get_first_child()
        while child is not None:
            nxt = child.get_next_sibling()
            self._content.remove(child)
            child = nxt
        status = Adw.StatusPage()
        status.set_icon_name("dialog-error-symbolic")
        status.set_title(tr("catalog_load_error"))
        status.set_description(message)
        self._content.append(status)
        return GLib.SOURCE_REMOVE

    def _on_loaded(self, packages: List[Package], featured: List[Package]) -> bool:
        self._all_packages = packages
        self._featured = featured
        self._loaded = True
        try:
            self._build_ui()
        except Exception as exc:
            import traceback
            traceback.print_exc()
            self._on_load_error(str(exc))
        return GLib.SOURCE_REMOVE

    def _build_ui(self):
                           
        child = self._content.get_first_child()
        while child is not None:
            nxt = child.get_next_sibling()
            self._content.remove(child)
            child = nxt

        if self._featured:
            self._content.append(self._build_featured_carousel())

        self._section_title = Gtk.Label(label=tr("popular_apps"))
        self._section_title.set_xalign(0)
        self._section_title.add_css_class("title-3")
        self._content.append(self._section_title)

        self._flowbox = Gtk.FlowBox()
        self._flowbox.set_selection_mode(Gtk.SelectionMode.NONE)
        self._flowbox.set_homogeneous(True)
        self._flowbox.set_column_spacing(12)
        self._flowbox.set_row_spacing(12)
        self._flowbox.set_max_children_per_line(4)
        self._flowbox.set_min_children_per_line(1)
        self._content.append(self._flowbox)

        self._category_empty = Adw.StatusPage()
        self._category_empty.set_icon_name("system-search-symbolic")
        self._category_empty.set_title(tr("no_apps_found"))
        self._category_empty.set_visible(False)
        self._content.append(self._category_empty)

        self._populate_grid()

    def _build_featured_carousel(self) -> Gtk.Widget:
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)

        title = Gtk.Label(label=tr("featured_apps"))
        title.set_xalign(0)
        title.add_css_class("title-3")
        box.append(title)

        carousel = Adw.Carousel()
        carousel.set_spacing(12)
        carousel.set_size_request(-1, 160)
        for pkg in self._featured[:10]:
            banner = FeaturedBanner(pkg)
            banner.connect("clicked", self._on_card_clicked)
            carousel.append(banner)
        box.append(carousel)

        dots = Adw.CarouselIndicatorDots()
        dots.set_carousel(carousel)
        box.append(dots)

        return box

    def _populate_grid(self):
                                
        child = self._flowbox.get_first_child()
        while child is not None:
            nxt = child.get_next_sibling()
            self._flowbox.remove(child)
            child = nxt

        if self._active_category == "All":
            pkgs = self._all_packages[:_POPULAR_APPS_LIMIT]
        else:
            pkgs = [p for p in self._all_packages if p.category == self._active_category]

        if not pkgs:
                                                                      
            self._flowbox.set_visible(False)
            self._category_empty.set_visible(True)
            return

        self._flowbox.set_visible(True)
        self._category_empty.set_visible(False)

        for pkg in pkgs:
            card = AppCard(pkg)
            card.connect("clicked", self._on_card_clicked)
            self._flowbox.append(card)

    def _on_card_clicked(self, button: Gtk.Button):
        self.emit("app-selected", button.pkg)

    def filter_by_category(self, category: str):
        self._active_category = category
        if not self._loaded:
            return
                                                                         
        if not hasattr(self, "_section_title"):
            return
        label = tr_category(category) if category != "All" else tr("category_all")
        self._section_title.set_label(f"{tr('popular_apps')} — {label}" if category != "All" else tr("popular_apps"))
        self._populate_grid()

    def refresh(self):
                                                                                 
        self._loaded = False
        GLib.idle_add(self._start_loading)
