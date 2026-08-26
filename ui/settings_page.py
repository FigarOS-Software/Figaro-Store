                                                  
from __future__ import annotations

import os
import sys
import subprocess

import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Gtk, Adw, GLib, GObject

import core.settings as app_settings
from core.i18n import tr, set_language, SUPPORTED
from backend.system_detect import show_xbps, show_apt, show_flatpak

_MAIN_PY = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "main.py"
)

_LANG_NAMES = {
    "auto": None,                                                        
    "en": "English",
    "es": "Español",
    "ca": "Català",
    "pt": "Português",
    "ja": "日本語",
    "ko": "한국어",
    "tr": "Türkçe",
    "fr": "Français",
    "it": "Italiano",
    "pl": "Polski",
    "ru": "Русский",
}

def _restart_app():
    print("[settings] restart requested, scheduling execv in 150ms", flush=True)
    GLib.timeout_add(150, _do_restart)

def _do_restart() -> bool:
    print(f"[settings] restarting now — language on disk is "
          f"{app_settings.get('language')!r}", flush=True)
                                                                     
    try:
        os.execv(sys.executable, [sys.executable, _MAIN_PY] + sys.argv[1:])
    except Exception as exc:
        print(f"[settings] execv failed: {exc}", flush=True)

    try:
        env = dict(
            os.environ,
            FIGARO_STORE_RESTART="1",
            FIGARO_STORE_PARENT_PID=str(os.getpid()),
        )
        subprocess.Popen(
            [sys.executable, _MAIN_PY] + sys.argv[1:],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            start_new_session=True, env=env,
        )
    except Exception as exc:
        print(f"[settings] fallback restart failed: {exc}", flush=True)

    app = Gtk.Application.get_default()
    if app:
        app.quit()
    return GLib.SOURCE_REMOVE

class SettingsPage(Adw.PreferencesPage):
\
\
\
\
\
       
    __gtype_name__ = "SettingsPage"

    __gsignals__ = {
        "language-changed": (GObject.SignalFlags.RUN_FIRST, None, (str,)),
                                                                    
        "sources-changed":  (GObject.SignalFlags.RUN_FIRST, None, ()),
                                                                          
        "settings-saved":   (GObject.SignalFlags.RUN_FIRST, None, ()),
    }

    def __init__(self):
        super().__init__()
        self._original_lang = app_settings.get("language", "auto")

        lang_group = Adw.PreferencesGroup(title=tr("settings_language"))
        self.add(lang_group)

        self._lang_model = Gtk.StringList()
        self._lang_codes: list[str] = []
        auto_label = tr("settings_language_auto")
        self._lang_model.append(auto_label)
        self._lang_codes.append("auto")
        for code in SUPPORTED:
            name = _LANG_NAMES.get(code)
            if name:
                self._lang_model.append(name)
                self._lang_codes.append(code)

        self._lang_row = Adw.ComboRow(title=tr("settings_language"))
        self._lang_row.set_model(self._lang_model)
        current_lang = app_settings.get("language", "auto")
        if current_lang in self._lang_codes:
            self._lang_row.set_selected(self._lang_codes.index(current_lang))
        lang_group.add(self._lang_row)

        sources_group = Adw.PreferencesGroup(title=tr("settings_store"))
        self.add(sources_group)

        self._flatpak_row = Adw.SwitchRow(title=tr("settings_show_flatpak"))
        self._flatpak_row.set_active(app_settings.get_bool("show_flatpak"))
        self._flatpak_row.set_visible(show_flatpak())
        sources_group.add(self._flatpak_row)

        self._xbps_row = Adw.SwitchRow(title=tr("settings_show_xbps"))
        self._xbps_row.set_active(app_settings.get_bool("show_xbps"))
        self._xbps_row.set_visible(show_xbps())
        sources_group.add(self._xbps_row)

        self._apt_row = Adw.SwitchRow(title=tr("settings_show_apt"))
        self._apt_row.set_active(app_settings.get_bool("show_apt"))
        self._apt_row.set_visible(show_apt())
        sources_group.add(self._apt_row)

        self._dev_pkgs_row = Adw.SwitchRow(title=tr("settings_show_dev_packages"))
        self._dev_pkgs_row.set_active(app_settings.get_bool("show_dev_packages"))
        sources_group.add(self._dev_pkgs_row)

        self._remote_group = Adw.PreferencesGroup(title=tr("settings_flatpak_remote"))
        self._remote_group.set_visible(show_flatpak())
        self.add(self._remote_group)

        remote_model = Gtk.StringList()
        remotes = ["flathub", "flathub-beta", "gnome-nightly"]
        for r in remotes:
            remote_model.append(r)
        self._remote_row = Adw.ComboRow(title=tr("settings_flatpak_remote"))
        self._remote_row.set_model(remote_model)
        current_remote = app_settings.get("flatpak_remote", "flathub")
        if current_remote in remotes:
            self._remote_row.set_selected(remotes.index(current_remote))
        self._remote_group.add(self._remote_row)
        self._remotes = remotes

        behavior_group = Adw.PreferencesGroup(title=tr("settings_behavior_section"))
        self.add(behavior_group)

        self._confirm_remove_row = Adw.SwitchRow(title=tr("settings_confirm_remove"))
        self._confirm_remove_row.set_active(app_settings.get_bool("confirm_before_remove"))
        behavior_group.add(self._confirm_remove_row)

        self._confirm_install_row = Adw.SwitchRow(title=tr("settings_confirm_install"))
        self._confirm_install_row.set_active(app_settings.get_bool("confirm_before_install"))
        behavior_group.add(self._confirm_install_row)

        view_group = Adw.PreferencesGroup(title=tr("settings_installed_view_section"))
        self.add(view_group)

        view_model = Gtk.StringList()
        view_model.append(tr("view_list"))
        view_model.append(tr("view_grid"))
        self._view_row = Adw.ComboRow(title=tr("settings_installed_view_section"))
        self._view_row.set_model(view_model)
        self._view_codes = ["list", "grid"]
        current_view = app_settings.get("installed_view", "list")
        if current_view in self._view_codes:
            self._view_row.set_selected(self._view_codes.index(current_view))
        view_group.add(self._view_row)

        self._orig_sources = self._current_sources()

        save_group = Adw.PreferencesGroup()
        self.add(save_group)

        save_row = Adw.ActionRow()
        self._save_btn = Gtk.Button(label=tr("settings_save"))
        self._save_btn.add_css_class("suggested-action")
        self._save_btn.add_css_class("pill")
        self._save_btn.set_valign(Gtk.Align.CENTER)
        self._save_btn.connect("clicked", self._on_save)
        save_row.add_suffix(self._save_btn)
        save_row.set_activatable_widget(self._save_btn)
        save_group.add(save_row)

    def _current_sources(self) -> tuple:
        return (
            self._flatpak_row.get_active(),
            self._xbps_row.get_active(),
            self._apt_row.get_active(),
            self._dev_pkgs_row.get_active(),
            self._view_codes[self._view_row.get_selected()],
        )

    def _on_save(self, _btn):
        new_lang = self._lang_codes[self._lang_row.get_selected()]
        lang_changed = new_lang != self._original_lang

        app_settings.set_value("language", new_lang)
        app_settings.set_bool("show_flatpak", self._flatpak_row.get_active())
        app_settings.set_bool("show_xbps", self._xbps_row.get_active())
        app_settings.set_bool("show_apt", self._apt_row.get_active())
        app_settings.set_bool("show_dev_packages", self._dev_pkgs_row.get_active())
        app_settings.set_value("flatpak_remote", self._remotes[self._remote_row.get_selected()])
        app_settings.set_bool("confirm_before_remove", self._confirm_remove_row.get_active())
        app_settings.set_bool("confirm_before_install", self._confirm_install_row.get_active())
        app_settings.set_value("installed_view", self._view_codes[self._view_row.get_selected()])
        app_settings.save()

        sources_changed = self._current_sources() != self._orig_sources
        self._orig_sources = self._current_sources()

        if lang_changed:
            self._ask_restart(new_lang)
        else:
            set_language(new_lang)
            if sources_changed:
                self.emit("sources-changed")
            self.emit("settings-saved")

    def _ask_restart(self, new_lang: str):
        dialog = Adw.AlertDialog(
            heading=tr("settings_restart_title"),
            body=tr("settings_restart_body"),
        )
        dialog.add_response("later", tr("settings_later_btn"))
        dialog.add_response("now", tr("settings_restart_btn"))
        dialog.set_response_appearance("now", Adw.ResponseAppearance.SUGGESTED)
        dialog.set_default_response("now")
        dialog.set_close_response("later")

        def _on_response(_dlg, response):
            if response == "now":
                _restart_app()
            else:
                                                                  
                set_language(new_lang)
                self._original_lang = new_lang
                self.emit("settings-saved")
                self.emit("language-changed", new_lang)

        dialog.connect("response", _on_response)
        dialog.present(self)
