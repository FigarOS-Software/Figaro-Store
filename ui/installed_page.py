                                                        
from __future__ import annotations

import re
import threading
from typing import List

import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Gtk, Adw, GLib, GObject

from core.i18n import tr
from backend.models import Package, TaskType
from backend.task_manager import TaskManager
from backend.blacklist import filter_packages
from backend.system_detect import show_xbps, show_apt, flatpak_visible
from .icon_widget import AppIconWidget
from .native_widgets import BadgeLabel, make_remove_button

def _pkg_fallback_icon(pkg: Package) -> str:
    for tag in pkg.tags:
        if tag.startswith("_category_icon:"):
            return tag[len("_category_icon:"):]
    return ""

_LIB_RUNTIME_RE = re.compile(r"^lib[a-z0-9][a-z0-9.+-]*\d(?:-[a-z0-9.]+)?$", re.IGNORECASE)
_DEV_SUFFIX_RE = re.compile(
    r"-(?:dev|devel|dbg|doc|docs|doc-base|static|headers|common-dev"
    r"|linux-kernel-headers|examples|gtk-doc|api)$",
    re.IGNORECASE,
)

def _is_dev_package(pkg: Package) -> bool:
    return bool(_LIB_RUNTIME_RE.match(pkg.name) or _DEV_SUFFIX_RE.search(pkg.name))

class InstalledRow(Adw.ActionRow):
\
\
\
\
\
\
       
    __gtype_name__ = "InstalledRow"

    __gsignals__ = {
        "remove-requested": (GObject.SignalFlags.RUN_FIRST, None, ()),
    }

    def __init__(self, pkg: Package):
        super().__init__()
        self.pkg = pkg
        self.set_title(pkg.name)
        self.set_subtitle(pkg.version or pkg.summary)
        self.set_activatable(True)

        icon = AppIconWidget(
            pkg.name, icon_name=pkg.icon_name, icon_url=pkg.icon_url,
            size=36, radius=9, fallback_icon_name=_pkg_fallback_icon(pkg),
        )
        self.add_prefix(icon)

        badge_type = pkg.badge_css_class
        self.add_suffix(BadgeLabel(pkg.source_label, badge_type))

        self._remove_btn = make_remove_button()
        self._remove_btn.set_valign(Gtk.Align.CENTER)
        self._remove_btn.connect("clicked", self._on_remove_clicked)
        self.add_suffix(self._remove_btn)

    def _on_remove_clicked(self, _btn):
        self._remove_btn.set_sensitive(False)
        self._remove_btn.set_label(tr("removing"))
        self.emit("remove-requested")

    def restore_remove_button(self):
\
\
                                     
        self._remove_btn.set_sensitive(True)
        self._remove_btn.set_label(tr("remove"))

class InstalledPage(Gtk.Box):
\
\
                                                    
    __gtype_name__ = "InstalledPage"

    __gsignals__ = {
        "app-selected": (GObject.SignalFlags.RUN_FIRST, None, (object,)),
    }

    def __init__(self, task_manager: TaskManager):
        super().__init__(orientation=Gtk.Orientation.VERTICAL)
        self._tm = task_manager
        self._all_installed: List[Package] = []
        self._filter_text = ""
        self._rows_by_key: dict[tuple, InstalledRow] = {}
        self._loading = False

        self._tm.connect("task-completed", self._on_task_completed)

        scroller = Gtk.ScrolledWindow()
        scroller.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        scroller.set_vexpand(True)
        self.append(scroller)

        clamp = Adw.Clamp()
        clamp.set_maximum_size(900)
        clamp.set_margin_top(16)
        clamp.set_margin_bottom(24)
        clamp.set_margin_start(16)
        clamp.set_margin_end(16)
        scroller.set_child(clamp)

        content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        clamp.set_child(content)

        title = Gtk.Label(label=tr("nav_installed"))
        title.set_xalign(0)
        title.add_css_class("title-3")
        content.append(title)

        self._search_entry = Gtk.SearchEntry()
        self._search_entry.set_placeholder_text(tr("search_placeholder"))
        self._search_entry.connect("search-changed", self._on_filter_changed)
        content.append(self._search_entry)

        self._view_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        content.append(self._view_box)
        self._list_box: Gtk.ListBox | None = None
        self._flow_box: Gtk.FlowBox | None = None

        self._status = Adw.StatusPage()
        self._status.set_icon_name("emblem-ok-symbolic")
        self._status.set_visible(False)
        content.append(self._status)

        self._spinner = Gtk.Spinner()
        self._spinner.set_spinning(True)
        self._spinner.set_size_request(28, 28)
        self._spinner.set_halign(Gtk.Align.CENTER)
        self._spinner.set_margin_top(24)
        content.append(self._spinner)

        GLib.idle_add(self.reload)

    def reload(self) -> bool:
\
                                                                 
        if self._loading:
            return GLib.SOURCE_REMOVE
        self._loading = True
        thread = threading.Thread(target=self._load_worker, daemon=True)
        thread.start()
        return GLib.SOURCE_REMOVE

    def _load_worker(self):
        import core.settings as app_settings
        packages: List[Package] = []
        if flatpak_visible():
            try:
                from backend import flatpak_backend
                packages.extend(flatpak_backend.list_installed())
            except Exception:
                pass
        if show_xbps() and app_settings.get_bool("show_xbps"):
            try:
                from backend import xbps_backend
                packages.extend(xbps_backend.list_installed())
            except Exception:
                pass
        if show_apt() and app_settings.get_bool("show_apt"):
            try:
                from backend import apt_backend
                packages.extend(apt_backend.list_installed())
            except Exception:
                pass

        packages = filter_packages(packages)

        if not app_settings.get_bool("show_dev_packages"):
            packages = [p for p in packages if not _is_dev_package(p)]

        GLib.idle_add(self._on_loaded, packages)

    def _on_loaded(self, packages: List[Package]) -> bool:
        self._loading = False
        self._spinner.set_visible(False)
        self._all_installed = packages

        child = self._view_box.get_first_child()
        while child is not None:
            nxt = child.get_next_sibling()
            self._view_box.remove(child)
            child = nxt
        self._list_box = None
        self._flow_box = None
        self._rows_by_key.clear()

        if not packages:
            self._status.set_title(tr("no_installed_apps"))
            self._status.set_visible(True)
            self._view_box.set_visible(False)
            return GLib.SOURCE_REMOVE

        self._status.set_visible(False)
        self._view_box.set_visible(True)
        packages_sorted = sorted(packages, key=lambda p: p.name.lower())

        import core.settings as app_settings
        use_grid = app_settings.get("installed_view", "list") == "grid"
        if use_grid:
            self._build_grid(packages_sorted)
        else:
            self._build_list(packages_sorted)

        return GLib.SOURCE_REMOVE

    def _build_list(self, packages_sorted: List[Package]):
        self._list_box = Gtk.ListBox()
        self._list_box.add_css_class("boxed-list")
        self._list_box.set_selection_mode(Gtk.SelectionMode.NONE)
        self._list_box.set_filter_func(self._filter_func)
        self._list_box.connect("row-activated", self._on_row_activated)
        self._view_box.append(self._list_box)

        for pkg in packages_sorted:
            row = InstalledRow(pkg)
            row.connect("remove-requested", self._on_remove_requested, pkg, row)
            self._rows_by_key[(pkg.source.value, pkg.name)] = row
            self._list_box.append(row)

    def _build_grid(self, packages_sorted: List[Package]):
        from .home_page import AppCard

        self._flow_box = Gtk.FlowBox()
        self._flow_box.set_selection_mode(Gtk.SelectionMode.NONE)
        self._flow_box.set_homogeneous(True)
        self._flow_box.set_column_spacing(12)
        self._flow_box.set_row_spacing(12)
        self._flow_box.set_max_children_per_line(4)
        self._flow_box.set_min_children_per_line(1)
        self._flow_box.set_filter_func(self._filter_grid_func)
        self._view_box.append(self._flow_box)

        for pkg in packages_sorted:
            card = AppCard(pkg)
            card.connect("clicked", self._on_card_clicked)
            self._flow_box.append(card)

    def _on_filter_changed(self, entry: Gtk.SearchEntry):
        self._filter_text = entry.get_text().strip().lower()
        if self._list_box is not None:
            self._list_box.invalidate_filter()
        if self._flow_box is not None:
            self._flow_box.invalidate_filter()

    def _filter_func(self, row: InstalledRow) -> bool:
        if not self._filter_text:
            return True
        return self._filter_text in row.pkg.name.lower()

    def _filter_grid_func(self, child) -> bool:
        if not self._filter_text:
            return True
        card = child.get_child()
        pkg = getattr(card, "pkg", None)
        if pkg is None:
            return True
        return self._filter_text in pkg.name.lower()

    def _on_row_activated(self, listbox, row):
        if isinstance(row, InstalledRow):
            self.emit("app-selected", row.pkg)

    def _on_card_clicked(self, button: Gtk.Button):
        self.emit("app-selected", button.pkg)

    def _on_remove_requested(self, row: InstalledRow, pkg: Package):
                                                                     
        from backend.blacklist import is_blacklisted
        if is_blacklisted(pkg):
            row.restore_remove_button()
            return

        import core.settings as app_settings
        if app_settings.get_bool("confirm_before_remove"):
            dialog = Adw.AlertDialog(
                heading=tr("remove"),
                body=tr("confirm_remove_message", name=pkg.name),
            )
            dialog.add_response("cancel", tr("cancel"))
            dialog.add_response("remove", tr("remove"))
            dialog.set_response_appearance("remove", Adw.ResponseAppearance.DESTRUCTIVE)
            dialog.set_default_response("cancel")
            dialog.set_close_response("cancel")

            def _on_response(_dlg, response):
                if response == "remove":
                    self._tm.submit(pkg, TaskType.REMOVE)
                else:
                    row.restore_remove_button()

            dialog.connect("response", _on_response)
            dialog.present(self)
        else:
            self._tm.submit(pkg, TaskType.REMOVE)

    def _on_task_completed(self, sender, task_id, success, message):
        task = self._tm.get_task(task_id)
        if task is None:
            return

        if task.task_type == TaskType.REMOVE:
            if success:
                                                                     
                GLib.idle_add(self.reload)
            else:
                                                                       
                key = (task.package.source.value, task.package.name)
                row = self._rows_by_key.get(key)
                if row is not None:
                    GLib.idle_add(row.restore_remove_button)
        elif task.task_type == TaskType.INSTALL and success:
                                                                        
            GLib.idle_add(self.reload)

    def refresh_task_state(self):
\
\
                                                  
        pass
