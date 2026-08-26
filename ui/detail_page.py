                                                    
from __future__ import annotations

import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Gtk, Adw, GObject, Pango

from core.i18n import tr
from backend.models import Package, PackageStatus, TaskType
from backend.task_manager import TaskManager
from backend.blacklist import is_blacklisted
from .icon_widget import AppIconWidget
from .native_widgets import BadgeLabel, make_install_button, make_remove_button

import re
import html as _html

def _appstream_html_to_pango(text: str) -> str:
    if not text:
        return ""

    s = text.strip()

    s = re.sub(r"(?is)<li[^>]*>\s*", "\u2022 ", s)
    s = re.sub(r"(?is)</li\s*>", "\n", s)
    s = re.sub(r"(?is)<ul[^>]*>|<ol[^>]*>", "\n", s)
    s = re.sub(r"(?is)</ul\s*>|</ol\s*>", "\n", s)
    s = re.sub(r"(?is)<p[^>]*>", "", s)
    s = re.sub(r"(?is)</p\s*>", "\n\n", s)
    s = re.sub(r"(?is)<br\s*/?>", "\n", s)

    s = re.sub(r"(?is)<b[^>]*>", "<b>", s)
    s = re.sub(r"(?is)</b\s*>", "</b>", s)
    s = re.sub(r"(?is)<strong[^>]*>", "<b>", s)
    s = re.sub(r"(?is)</strong\s*>", "</b>", s)
    s = re.sub(r"(?is)<i[^>]*>", "<i>", s)
    s = re.sub(r"(?is)</i\s*>", "</i>", s)
    s = re.sub(r"(?is)<em[^>]*>", "<i>", s)
    s = re.sub(r"(?is)</em\s*>", "</i>", s)

    keep_tags = {"b", "i", "u"}

    def _escape_or_keep(m: re.Match) -> str:
        tag = m.group(0)
        name = re.sub(r"[</> ]", "", m.group(1)).lower()
        if name in keep_tags:
            return tag
        return ""

    s = re.sub(r"<(/?\w+)[^>]*>", _escape_or_keep, s)

    parts = re.split(r"(<b>|</b>|<i>|</i>|<u>|</u>)", s)
    rebuilt = []
    for part in parts:
        if part in ("<b>", "</b>", "<i>", "</i>", "<u>", "</u>"):
            rebuilt.append(part)
        else:
            rebuilt.append(_html.escape(_html.unescape(part), quote=False))
    s = "".join(rebuilt)

    s = re.sub(r"[ \t]+", " ", s)
    s = re.sub(r"\n[ \t]+", "\n", s)
    s = re.sub(r"\n{3,}", "\n\n", s)
    s = s.strip()

    return s

def _meta_row(label: str, value: str) -> Adw.ActionRow:
    row = Adw.ActionRow(title=label)
    row.set_subtitle(value or "—")
    row.add_css_class("property")
    return row

class AppDetailPage(GObject.Object):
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
       
    __gtype_name__ = "AppDetailPage"

    __gsignals__ = {
                                                                            
        "task-started": (GObject.SignalFlags.RUN_FIRST, None, (object, object)),
    }

    def __init__(self, task_manager: TaskManager):
        super().__init__()
        self.widget = Adw.ToolbarView()
        self._tm = task_manager
        self._package: Package | None = None
                                                                       
        self._pending: dict[str, tuple[str, TaskType]] = {}
        self._reinstall_task_id: str | None = None
        self._reinstall_pkg_id: str | None = None
        self._is_protected: bool = False

        self._tm.connect("task-completed", self._on_task_finished)

        header = Adw.HeaderBar()
        self.widget.add_top_bar(header)

        scroller = Gtk.ScrolledWindow()
        scroller.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        scroller.set_vexpand(True)
        self.widget.set_content(scroller)

        clamp = Adw.Clamp()
        clamp.set_maximum_size(800)
        clamp.set_margin_top(24)
        clamp.set_margin_bottom(32)
        clamp.set_margin_start(20)
        clamp.set_margin_end(20)
        scroller.set_child(clamp)

        self._content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=20)
        clamp.set_child(self._content)

        hero = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=20)

        self._icon = AppIconWidget("App", size=88, radius=20)
        hero.append(self._icon)

        name_col = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        name_col.set_hexpand(True)
        name_col.set_valign(Gtk.Align.CENTER)

        self._name_lbl = Gtk.Label(label="")
        self._name_lbl.set_xalign(0)
        self._name_lbl.add_css_class("title-1")
        name_col.append(self._name_lbl)

        badge_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        self._source_badge = BadgeLabel("Flatpak", "flatpak")
        badge_row.append(self._source_badge)
        self._installed_badge = BadgeLabel(tr("badge_installed"), "installed")
        self._installed_badge.set_visible(False)
        badge_row.append(self._installed_badge)
        self._version_lbl = Gtk.Label(label="")
        self._version_lbl.add_css_class("dim-label")
        badge_row.append(self._version_lbl)
        name_col.append(badge_row)

        self._protected_lbl = Gtk.Label(label="")
        self._protected_lbl.set_xalign(0)
        self._protected_lbl.set_wrap(True)
        self._protected_lbl.add_css_class("caption")
        self._protected_lbl.add_css_class("warning")
        self._protected_lbl.set_visible(False)
        name_col.append(self._protected_lbl)

        self._stars_lbl = Gtk.Label(label="")
        self._stars_lbl.set_xalign(0)
        self._stars_lbl.add_css_class("accent")
        name_col.append(self._stars_lbl)

        hero.append(name_col)

        btn_col = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        btn_col.set_valign(Gtk.Align.START)

        self._install_btn = make_install_button()
        self._install_btn.connect("clicked", self._on_install)
        btn_col.append(self._install_btn)

        self._reinstall_btn = Gtk.Button(label=tr("reinstall"))
        self._reinstall_btn.add_css_class("pill")
        self._reinstall_btn.set_icon_name("view-refresh-symbolic")
        self._reinstall_btn.set_visible(False)
        self._reinstall_btn.connect("clicked", self._on_reinstall)
        btn_col.append(self._reinstall_btn)

        self._remove_btn = make_remove_button()
        self._remove_btn.set_visible(False)
        self._remove_btn.connect("clicked", self._on_remove)
        btn_col.append(self._remove_btn)

        hero.append(btn_col)
        self._content.append(hero)
        self._content.append(Gtk.Separator())

        self._summary_lbl = Gtk.Label(label="")
        self._summary_lbl.set_xalign(0)
        self._summary_lbl.set_wrap(True)
        self._summary_lbl.add_css_class("dim-summary")
        self._content.append(self._summary_lbl)

        self._desc_lbl = Gtk.Label(label="")
        self._desc_lbl.set_xalign(0)
        self._desc_lbl.set_valign(Gtk.Align.START)
        self._desc_lbl.set_wrap(True)
        self._desc_lbl.set_wrap_mode(Pango.WrapMode.WORD_CHAR)
        self._desc_lbl.set_use_markup(True)
        self._desc_lbl.set_selectable(True)
        self._content.append(self._desc_lbl)

        self._content.append(Gtk.Separator())

        meta_title = Gtk.Label(label=tr("details_section"))
        meta_title.set_xalign(0)
        meta_title.add_css_class("title-3")
        self._content.append(meta_title)

        self._meta_list = Gtk.ListBox()
        self._meta_list.add_css_class("boxed-list")
        self._meta_list.set_selection_mode(Gtk.SelectionMode.NONE)
        self._content.append(self._meta_list)

    def set_package(self, pkg: Package):
        self._package = pkg

        if self._reinstall_pkg_id and self._reinstall_pkg_id != pkg.id:
            self._reinstall_task_id = None
            self._reinstall_pkg_id = None

        self._icon.set_package(
            pkg.name, icon_name=pkg.icon_name, icon_url=pkg.icon_url,
        )

        self._name_lbl.set_label(pkg.name)
        self._version_lbl.set_label(pkg.version or "")

        self._source_badge.set_badge_type(pkg.badge_css_class)
        self._source_badge.set_label(pkg.source_label)

        if pkg.rating > 0:
            filled = round(pkg.rating / 2)
            self._stars_lbl.set_label("★" * filled + "☆" * (5 - filled))
        else:
            self._stars_lbl.set_label("")

        self._is_protected = is_blacklisted(pkg)
        self._protected_lbl.set_label(tr("pkg_protected"))
        self._protected_lbl.set_visible(self._is_protected)

        self._refresh_buttons()

        has_desc = bool(pkg.description and pkg.description.strip())
        if not has_desc:
            self._summary_lbl.set_label(pkg.summary)
            self._summary_lbl.set_visible(True)
            self._desc_lbl.set_visible(False)
        else:
            summary_is_dup = (
                pkg.summary.strip() == pkg.description.strip()
                or pkg.description.strip().startswith(pkg.summary.strip())
            )
            self._summary_lbl.set_label("" if summary_is_dup else pkg.summary)
            self._summary_lbl.set_visible(not summary_is_dup)
            self._desc_lbl.set_markup(_appstream_html_to_pango(pkg.description))
            self._desc_lbl.set_visible(True)

        row = self._meta_list.get_row_at_index(0)
        while row is not None:
            self._meta_list.remove(row)
            row = self._meta_list.get_row_at_index(0)

        self._meta_list.append(_meta_row(tr("meta_developer"), pkg.developer))
        self._meta_list.append(_meta_row(tr("meta_version"), pkg.version))
        self._meta_list.append(_meta_row(tr("meta_size"), pkg.size_str))
        self._meta_list.append(_meta_row(tr("meta_source"), pkg.source_label))
        self._meta_list.append(_meta_row(tr("meta_category"), pkg.category))
        if pkg.license:
            self._meta_list.append(_meta_row(tr("meta_license"), pkg.license))
        if pkg.website:
            self._meta_list.append(_meta_row(tr("meta_website"), pkg.website))
        if pkg.appstream_id:
            self._meta_list.append(_meta_row(tr("meta_app_id"), pkg.appstream_id))

    def _has_active_task_for(self, pkg: Package) -> bool:
\
\
                                                  
        return any(
            t.package.id == pkg.id
            for t in self._tm.active_tasks
        )

    def _refresh_buttons(self):
        if not self._package:
            return
        installed = self._package.is_installed
        busy = self._has_active_task_for(self._package)

        self._installed_badge.set_visible(installed)
        self._install_btn.set_visible(not installed)
        self._install_btn.set_sensitive(not busy)
        self._install_btn.set_label(tr("installing") if busy else tr("install"))

        can_modify = installed and not self._is_protected
        self._reinstall_btn.set_visible(can_modify)
        self._reinstall_btn.set_sensitive(not busy)
        self._reinstall_btn.set_label(tr("reinstalling") if busy else tr("reinstall"))
        self._remove_btn.set_visible(can_modify)
        self._remove_btn.set_sensitive(not busy)
        self._remove_btn.set_label(tr("removing") if busy else tr("remove"))

    def _on_install(self, _btn):
        if not self._package:
            return
        if self._has_active_task_for(self._package):
            return                                               
        import core.settings as app_settings
        if app_settings.get_bool("confirm_before_install"):
            self._confirm(
                tr("install"),
                tr("confirm_install_message", name=self._package.name),
                "install",
                self._do_install,
            )
        else:
            self._do_install()

    def _on_remove(self, _btn):
        if not self._package:
            return
                                                                          
        if self._is_protected:
            return
        if self._has_active_task_for(self._package):
            return
        import core.settings as app_settings
        if app_settings.get_bool("confirm_before_remove"):
            self._confirm(
                tr("remove"),
                tr("confirm_remove_message", name=self._package.name),
                "remove",
                self._do_remove,
                destructive=True,
            )
        else:
            self._do_remove()

    def _on_reinstall(self, _btn):
        if not self._package or self._is_protected:
            return
        if self._has_active_task_for(self._package):
            return
        import core.settings as app_settings
        if app_settings.get_bool("confirm_before_install"):
            self._confirm(
                tr("reinstall"),
                tr("confirm_reinstall_message", name=self._package.name),
                "reinstall",
                self._do_reinstall,
            )
        else:
            self._do_reinstall()

    def _confirm(self, title: str, body: str, ok_id: str, on_confirm, destructive: bool = False):
        dialog = Adw.AlertDialog(heading=title, body=body)
        dialog.add_response("cancel", tr("cancel"))
        dialog.add_response(ok_id, title)
        if destructive:
            dialog.set_response_appearance(ok_id, Adw.ResponseAppearance.DESTRUCTIVE)
        else:
            dialog.set_response_appearance(ok_id, Adw.ResponseAppearance.SUGGESTED)
        dialog.set_default_response(ok_id)
        dialog.set_close_response("cancel")

        def _on_response(_dlg, response):
            if response == ok_id:
                on_confirm()

        dialog.connect("response", _on_response)
        dialog.present(self)

    def _do_install(self):
        task = self._tm.submit(self._package, TaskType.INSTALL)
        self._pending[task.id] = (self._package.id, TaskType.INSTALL)
        self._install_btn.set_sensitive(False)
        self._install_btn.set_label(tr("installing"))
        self.emit("task-started", self._package, TaskType.INSTALL)

    def _do_remove(self):
        task = self._tm.submit(self._package, TaskType.REMOVE)
        self._pending[task.id] = (self._package.id, TaskType.REMOVE)
        self._remove_btn.set_sensitive(False)
        self._remove_btn.set_label(tr("removing"))
        self.emit("task-started", self._package, TaskType.REMOVE)

    def _do_reinstall(self):
                                                                   
        task = self._tm.submit(self._package, TaskType.REMOVE)
        self._pending[task.id] = (self._package.id, TaskType.REMOVE)
        self._reinstall_task_id = task.id
        self._reinstall_pkg_id = self._package.id
        self._reinstall_btn.set_sensitive(False)
        self._reinstall_btn.set_label(tr("reinstalling"))
        self._remove_btn.set_sensitive(False)
        self.emit("task-started", self._package, TaskType.REMOVE)

    def _on_task_finished(self, sender, task_id: str, success: bool, message: str):
        entry = self._pending.pop(task_id, None)
        if entry is None or not self._package:
            return

        pkg_id, task_type = entry
                                                                       
        if pkg_id != self._package.id:
            return

        is_reinstall_remove_step = (
            task_id == self._reinstall_task_id
            and pkg_id == self._reinstall_pkg_id
        )

        if success:
            if task_type == TaskType.INSTALL:
                self._package.status = PackageStatus.INSTALLED
            elif task_type == TaskType.REMOVE:
                self._package.status = PackageStatus.NOT_INSTALLED
                if is_reinstall_remove_step:
                    self._reinstall_task_id = None
                    self._reinstall_pkg_id = None
                    install_task = self._tm.submit(self._package, TaskType.INSTALL)
                    self._pending[install_task.id] = (self._package.id, TaskType.INSTALL)
                    self.emit("task-started", self._package, TaskType.INSTALL)
                    return                                                
        elif is_reinstall_remove_step:
            self._reinstall_task_id = None
            self._reinstall_pkg_id = None

        self._refresh_buttons()
