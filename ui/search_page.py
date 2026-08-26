                                                   
from __future__ import annotations

import threading
from typing import List

import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Gtk, Adw, GLib, GObject

from backend.models import Package
from core.i18n import tr, get_current_language
from .home_page import AppCard

_SEARCH_LIMIT = 200

class SearchPage(Gtk.Box):
\
\
\
\
\
       
    __gtype_name__ = "SearchPage"

    __gsignals__ = {
        "app-selected": (GObject.SignalFlags.RUN_FIRST, None, (object,)),
    }

    def __init__(self):
        super().__init__(orientation=Gtk.Orientation.VERTICAL)

        self._query = ""
        self._search_seq = 0                                              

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

        self._content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        self._clamp.set_child(self._content)

        self._title = Gtk.Label()
        self._title.set_xalign(0)
        self._title.add_css_class("title-3")
        self._content.append(self._title)

        self._flowbox = Gtk.FlowBox()
        self._flowbox.set_selection_mode(Gtk.SelectionMode.NONE)
        self._flowbox.set_homogeneous(True)
        self._flowbox.set_column_spacing(12)
        self._flowbox.set_row_spacing(12)
        self._flowbox.set_max_children_per_line(4)
        self._flowbox.set_min_children_per_line(1)
        self._content.append(self._flowbox)

        self._empty_status = Adw.StatusPage()
        self._empty_status.set_icon_name("system-search-symbolic")
        self._empty_status.set_visible(False)
        self._content.append(self._empty_status)

    def set_query(self, query: str):
        self._query = query
        self._search_seq += 1
        seq = self._search_seq

        self._title.set_label(tr("search_results_for", query=query) if query else "")
        self._empty_status.set_visible(False)
        self._clear_grid()
        self._show_loading_placeholder()

        thread = threading.Thread(target=self._search_worker, args=(query, seq), daemon=True)
        thread.start()

    def _search_worker(self, query: str, seq: int):
        from core.catalog import search_catalog, enrich_with_installed_status
        lang = get_current_language()
        try:
            results = search_catalog(query, lang, limit=_SEARCH_LIMIT)
            results = enrich_with_installed_status(results)
        except Exception:
            results = []
        GLib.idle_add(self._on_results, results, seq)

    def _on_results(self, results: List[Package], seq: int) -> bool:
        if seq != self._search_seq:
            return GLib.SOURCE_REMOVE                                

        self._clear_grid()

        if not results:
            self._empty_status.set_title(tr("no_apps_found"))
            self._empty_status.set_description(tr("search_try_another"))
            self._empty_status.set_visible(True)
            self._flowbox.set_visible(False)
            return GLib.SOURCE_REMOVE

        self._empty_status.set_visible(False)
        self._flowbox.set_visible(True)
        for pkg in results:
            card = AppCard(pkg)
            card.connect("clicked", self._on_card_clicked)
            self._flowbox.append(card)

        return GLib.SOURCE_REMOVE

    def _show_loading_placeholder(self):
        self._flowbox.set_visible(True)
        spinner_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        spinner_box.set_valign(Gtk.Align.CENTER)
        spinner_box.set_halign(Gtk.Align.CENTER)
        spinner = Gtk.Spinner()
        spinner.set_spinning(True)
        spinner.set_size_request(28, 28)
        spinner_box.append(spinner)
        self._flowbox.append(spinner_box)

    def _clear_grid(self):
        child = self._flowbox.get_first_child()
        while child is not None:
            nxt = child.get_next_sibling()
            self._flowbox.remove(child)
            child = nxt

    def _on_card_clicked(self, button: Gtk.Button):
        self.emit("app-selected", button.pkg)
