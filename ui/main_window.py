                                                                       
from __future__ import annotations

import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Gtk, Adw, GLib

from backend.task_manager import TaskManager
from backend.models import TaskType, TaskState
from backend import notifier

from .home_page import HomePage, CATEGORIES, CATEGORY_META
from .native_widgets import install_css

from core.i18n import tr, tr_category

PAGE_EXPLORE   = "explore"
PAGE_SEARCH    = "search"
PAGE_INSTALLED = "installed"
PAGE_TASKS     = "tasks"
PAGE_DETAIL    = "detail"
PAGE_SETTINGS  = "settings"
PAGE_ABOUT     = "about"

_SEARCH_DEBOUNCE_MS = 250

class MainWindow(Adw.ApplicationWindow):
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
       
    def __init__(self, application: Adw.Application):
        super().__init__(application=application)
        self.set_title(tr("app_name"))
        self.set_default_size(1040, 680)
        self.set_size_request(760, 500)

        notifier.set_app(application)
        install_css()

        self._search_debounce_id = None

        self._task_manager = TaskManager()
        self._task_manager.connect("task-added", self._on_tasks_changed)
        self._task_manager.connect("task-completed", self._on_tasks_changed)
        self._task_manager.connect("task-completed", self._on_task_completed_toast)
        self._task_manager.connect("task-completed", self._on_task_completed_refresh)

        self._toast_overlay = Adw.ToastOverlay()
        self.set_content(self._toast_overlay)

        self._nav_view = Adw.NavigationView()
        self._toast_overlay.set_child(self._nav_view)

        self._sidebar_ready = False

        shell_page = Adw.NavigationPage(title=tr("app_name"))
        shell_page.set_tag("shell")
        shell_page.set_child(self._build_shell())
        self._nav_view.add(shell_page)

        self._sidebar_ready = True

        self._detail_page_widget = None                         
        self._detail_nav_page = None

        GLib.idle_add(self._init_home_page)

    def _build_shell(self) -> Gtk.Widget:
        self._split_view = Adw.NavigationSplitView()
        self._split_view.set_min_sidebar_width(230)
        self._split_view.set_max_sidebar_width(280)

        sidebar_page = Adw.NavigationPage(title=tr("app_name"))
        sidebar_page.set_child(self._build_sidebar())
        self._split_view.set_sidebar(sidebar_page)

        content_page = Adw.NavigationPage(title=tr("app_name"))
        content_page.set_child(self._build_content())
        self._split_view.set_content(content_page)

        return self._split_view

    def _build_sidebar(self) -> Gtk.Widget:
        toolbar = Adw.ToolbarView()

        header = Adw.HeaderBar()
        header.set_show_end_title_buttons(False)
        header.set_title_widget(Gtk.Label(label=tr("app_name")))
        toolbar.add_top_bar(header)

        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)

        search_bin = Adw.Bin()
        search_bin.set_margin_start(12)
        search_bin.set_margin_end(12)
        search_bin.set_margin_top(8)
        search_bin.set_margin_bottom(8)
        self._search_entry = Gtk.SearchEntry()
        self._search_entry.set_placeholder_text(tr("search_placeholder"))
        self._search_entry.connect("search-changed", self._on_search_changed)
        self._search_entry.connect("activate", self._on_search_enter)
        search_bin.set_child(self._search_entry)
        box.append(search_bin)

        self._nav_list = Gtk.ListBox()
        self._nav_list.add_css_class("navigation-sidebar")
        self._nav_list.set_selection_mode(Gtk.SelectionMode.SINGLE)
        self._nav_list.connect("row-selected", self._on_nav_row_selected)

        self._row_explore   = self._make_nav_row("go-home-symbolic", tr("nav_explore"))
        self._row_installed = self._make_nav_row("emblem-ok-symbolic", tr("nav_installed"))
        self._row_tasks, self._tasks_badge = self._make_nav_row_with_badge(
            "view-list-ordered-symbolic", tr("nav_tasks")
        )

        for row in (self._row_explore, self._row_installed, self._row_tasks):
            self._nav_list.append(row)

        box.append(self._nav_list)

        cat_label = Gtk.Label(label=tr("nav_categories"))
        cat_label.add_css_class("caption-heading")
        cat_label.add_css_class("dim-label")
        cat_label.set_xalign(0)
        cat_label.set_margin_start(16)
        cat_label.set_margin_top(12)
        cat_label.set_margin_bottom(4)
        box.append(cat_label)

        self._cat_list = Gtk.ListBox()
        self._cat_list.add_css_class("navigation-sidebar")
        self._cat_list.set_selection_mode(Gtk.SelectionMode.SINGLE)
        self._cat_list.connect("row-selected", self._on_category_row_selected)
        self._category_rows: dict[str, Gtk.ListBoxRow] = {}
        for cat in CATEGORIES:
            icon_name, _accent = CATEGORY_META.get(cat, ("folder-symbolic", "#999999"))
            label = tr_category(cat) if cat != "All" else tr("category_all")
            row = self._make_nav_row(icon_name, label)
            self._category_rows[cat] = row
            self._cat_list.append(row)

        scroller = Gtk.ScrolledWindow()
        scroller.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        scroller.set_vexpand(True)
        scroller.set_child(self._cat_list)
        box.append(scroller)

        bottom = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        self._row_settings = self._make_nav_row("emblem-system-symbolic", tr("nav_settings"))
        self._row_about = self._make_nav_row("help-about-symbolic", tr("nav_about"))
        footer_list = Gtk.ListBox()
        footer_list.add_css_class("navigation-sidebar")
        footer_list.set_selection_mode(Gtk.SelectionMode.SINGLE)
        footer_list.connect("row-selected", self._on_footer_row_selected)
        footer_list.append(self._row_settings)
        footer_list.append(self._row_about)
        bottom.append(footer_list)
        box.append(bottom)

        toolbar.set_content(box)
        return toolbar

    def _make_nav_row(self, icon_name: str, label: str) -> Gtk.ListBoxRow:
        row = Gtk.ListBoxRow()
        content = Adw.ActionRow(title=label)
        content.set_activatable(False)
        content.add_prefix(Gtk.Image.new_from_icon_name(icon_name))
        row.set_child(content)
        return row

    def _make_nav_row_with_badge(self, icon_name: str, label: str):
        row = Gtk.ListBoxRow()
        content = Adw.ActionRow(title=label)
        content.set_activatable(False)
        content.add_prefix(Gtk.Image.new_from_icon_name(icon_name))
        badge = Gtk.Label(label="")
        badge.add_css_class("caption-heading")
        badge.add_css_class("accent")
        badge.set_visible(False)
        content.add_suffix(badge)
        row.set_child(content)
        return row, badge

    def _build_content(self) -> Gtk.Widget:
        self._toolbar_view = Adw.ToolbarView()

        self._content_header = Adw.HeaderBar()
        self._toolbar_view.add_top_bar(self._content_header)

        self._view_stack = Adw.ViewStack()
        self._view_stack.set_vexpand(True)

        for name in (PAGE_EXPLORE, PAGE_SEARCH, PAGE_INSTALLED, PAGE_TASKS,
                     PAGE_SETTINGS, PAGE_ABOUT):
            self._view_stack.add_named(self._make_loading_page(), name)

        self._pages_built: dict[str, Gtk.Widget] = {}

        self._toolbar_view.set_content(self._view_stack)
        return self._toolbar_view

    def _make_loading_page(self) -> Gtk.Widget:
        status = Adw.StatusPage()
        status.set_title(tr("loading"))
        spinner = Gtk.Spinner()
        spinner.set_spinning(True)
        spinner.set_size_request(32, 32)
        status.set_child(spinner)
        return status

    def _init_home_page(self) -> bool:
        self._ensure_page(PAGE_EXPLORE)
        self._view_stack.set_visible_child_name(PAGE_EXPLORE)
                                                                           
        self._nav_list.select_row(self._row_explore)
        return GLib.SOURCE_REMOVE

    def _ensure_page(self, name: str) -> Gtk.Widget:
        if name in self._pages_built:
            return self._pages_built[name]

        page = self._create_page(name)
        self._pages_built[name] = page
        self._connect_page_signals(name, page)

        old_child = self._view_stack.get_child_by_name(name)
        if old_child is not None:
            self._view_stack.remove(old_child)
        self._view_stack.add_named(page, name)
        return page

    def _create_page(self, name: str) -> Gtk.Widget:
        if name == PAGE_EXPLORE:
            return HomePage()
        if name == PAGE_SEARCH:
            from .search_page import SearchPage
            return SearchPage()
        if name == PAGE_INSTALLED:
            from .installed_page import InstalledPage
            return InstalledPage(self._task_manager)
        if name == PAGE_TASKS:
            from .tasks_page import TasksPage
            return TasksPage(self._task_manager)
        if name == PAGE_SETTINGS:
            from .settings_page import SettingsPage
            return SettingsPage()
        if name == PAGE_ABOUT:
            from .about_page import AboutPage
            return AboutPage()
        raise ValueError(f"Unknown page: {name}")

    def _connect_page_signals(self, name: str, page: Gtk.Widget):
        if name == PAGE_EXPLORE:
            page.connect("app-selected", self._on_app_selected)
        elif name == PAGE_SEARCH:
            page.connect("app-selected", self._on_app_selected)
        elif name == PAGE_INSTALLED:
            page.connect("app-selected", self._on_app_selected)
        elif name == PAGE_SETTINGS:
            page.connect("language-changed", self._on_language_changed)
            page.connect("sources-changed", self._on_sources_changed)
            page.connect("settings-saved", self._on_settings_saved)

    def _on_nav_row_selected(self, listbox, row):
        if not self._sidebar_ready or row is None:
            return
        self._cat_list.select_row(None)
        if row == self._row_explore:
            self._show_page(PAGE_EXPLORE)
        elif row == self._row_installed:
            self._show_page(PAGE_INSTALLED)
        elif row == self._row_tasks:
            self._show_page(PAGE_TASKS)

    def _on_footer_row_selected(self, listbox, row):
        if not self._sidebar_ready or row is None:
            return
        self._nav_list.select_row(None)
        self._cat_list.select_row(None)
        if row == self._row_settings:
            self._show_page(PAGE_SETTINGS)
        elif row == self._row_about:
            self._show_page(PAGE_ABOUT)

    def _on_category_row_selected(self, listbox, row):
        if not self._sidebar_ready or row is None:
            return
        self._nav_list.select_row(None)
        for cat, cat_row in self._category_rows.items():
            if cat_row == row:
                page = self._ensure_page(PAGE_EXPLORE)
                page.filter_by_category(cat)
                self._show_page(PAGE_EXPLORE)
                return

    def _show_page(self, name: str):
        self._ensure_page(name)
        self._view_stack.set_visible_child_name(name)
                                                                       
        visible = self._nav_view.get_visible_page()
        if visible is not None and visible.get_tag() != "shell":
            self._nav_view.pop_to_tag("shell")

    def _on_search_changed(self, entry: Gtk.SearchEntry):
        query = entry.get_text().strip()
                                                    
        if self._search_debounce_id is not None:
            GLib.source_remove(self._search_debounce_id)
            self._search_debounce_id = None

        if not query:
                                                                     
            if self._sidebar_ready:
                self._nav_list.select_row(self._row_explore)
            return

        self._search_debounce_id = GLib.timeout_add(
            _SEARCH_DEBOUNCE_MS, self._dispatch_search, query
        )

    def _on_search_enter(self, entry: Gtk.SearchEntry):
                                                    
        query = entry.get_text().strip()
        if self._search_debounce_id is not None:
            GLib.source_remove(self._search_debounce_id)
            self._search_debounce_id = None
        if query:
            self._dispatch_search(query)

    def _dispatch_search(self, query: str) -> bool:
        self._search_debounce_id = None
        page = self._ensure_page(PAGE_SEARCH)
        page.set_query(query)
        self._nav_list.select_row(None)
        self._cat_list.select_row(None)
        self._show_page(PAGE_SEARCH)
        return GLib.SOURCE_REMOVE

    def _on_app_selected(self, sender, package):
        try:
            from .detail_page import AppDetailPage

            if self._detail_page_widget is None:
                self._detail_page_widget = AppDetailPage(self._task_manager)
                self._detail_page_widget.connect("task-started", self._on_task_started)
                nav_page = Adw.NavigationPage(title=tr("app_details"))
                nav_page.set_tag("detail")
                nav_page.set_child(self._detail_page_widget.widget)
                self._detail_nav_page = nav_page
            else:
                nav_page = self._detail_nav_page

            self._detail_page_widget.set_package(package)
            nav_page.set_title(package.name)
            self._nav_view.push(nav_page)
        except Exception:
            import sys
            import traceback
            print("[main_window] EXCEPTION in _on_app_selected:", file=sys.stderr, flush=True)
            traceback.print_exc()

    def _on_task_started(self, sender, package, task_type):
        self._on_tasks_changed()

    def _on_tasks_changed(self, *args):
        count = len(self._task_manager.active_tasks)
        if count > 0:
            self._tasks_badge.set_label(str(count))
            self._tasks_badge.set_visible(True)
        else:
            self._tasks_badge.set_visible(False)
        if PAGE_TASKS in self._pages_built:
            self._pages_built[PAGE_TASKS].refresh()
        if PAGE_INSTALLED in self._pages_built:
            self._pages_built[PAGE_INSTALLED].refresh_task_state()

    def _on_task_completed_toast(self, sender, task_id, success, message):
        task = self._task_manager.get_task(task_id)
        if task is None:
            return
                                                                   
        if task.state == TaskState.CANCELLED:
            return
        if success:
            toast = Adw.Toast(title=f"{task.package.name}: {tr('task_done')}")
        else:
            toast = Adw.Toast(title=f"{task.package.name}: {tr('task_failed')}")
            toast.set_button_label(tr("tasks_view"))
            toast.connect("button-clicked", lambda t: self._show_page(PAGE_TASKS))
        toast.set_timeout(4)
        self._toast_overlay.add_toast(toast)

    def _on_task_completed_refresh(self, sender, task_id, success, message):
                                                                    
        if not success:
            return
        task = self._task_manager.get_task(task_id)
        if task is None or task.task_type not in (TaskType.INSTALL, TaskType.REMOVE):
            return
        home = self._pages_built.get(PAGE_EXPLORE)
        if home is not None:
            home.refresh()

    def _on_settings_saved(self, sender):
        toast = Adw.Toast(title=tr("settings_saved"))
        toast.set_timeout(3)
        self._toast_overlay.add_toast(toast)

    def _on_sources_changed(self, sender):
                                                                      
        installed = self._pages_built.get(PAGE_INSTALLED)
        if installed is not None:
            installed.reload()
        home = self._pages_built.get(PAGE_EXPLORE)
        if home is not None:
            home.refresh()

    def _on_language_changed(self, sender, lang_code: str):
                                                                        
        home = self._pages_built.get(PAGE_EXPLORE)
        if home is not None:
            home.refresh()
        installed = self._pages_built.get(PAGE_INSTALLED)
        if installed is not None:
            installed.reload()
        toast = Adw.Toast(title=tr("restart_required"))
        toast.set_timeout(4)
        self._toast_overlay.add_toast(toast)
