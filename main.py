                      
import os
import sys
import time

_ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _ROOT)

import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Gtk, Adw, Gio, GLib

import core.settings as app_settings
from core.i18n import set_language, tr

if os.environ.get("FIGARO_STORE_RESTART") == "1":
    parent_pid = os.environ.get("FIGARO_STORE_PARENT_PID", "")
    if parent_pid.isdigit():
        deadline = time.time() + 6.0
        while time.time() < deadline and os.path.exists(f"/proc/{parent_pid}"):
            time.sleep(0.1)
    os.environ.pop("FIGARO_STORE_RESTART", None)
    os.environ.pop("FIGARO_STORE_PARENT_PID", None)

_configured_lang = app_settings.get("language", "auto")
if _configured_lang in ("auto", ""):
    from core.i18n import detect_system_language
    _configured_lang = detect_system_language()
set_language(_configured_lang)

import core.libwx as libwx

_APP_ID = "com.figarsoftware.FigaroStore"

class FigaroStoreApplication(Adw.Application):
\
\
\
\
\
\
\
       
    def __init__(self):
        super().__init__(
            application_id=_APP_ID,
            flags=Gio.ApplicationFlags.DEFAULT_FLAGS,
        )
        self._window = None
        GLib.set_application_name(tr("app_name"))
        GLib.set_prgname("figaro-store")

    def do_activate(self):
        from ui.main_window import MainWindow

        if self._window is None:
            self._window = MainWindow(application=self)
        self._window.present()

def _run_dialog(dialog: Gtk.AlertDialog) -> int:
\
\
\
                                                                   
    result = {"choice": -1}
    loop = GLib.MainLoop()

    def _on_response(source, res, _data):
        try:
            result["choice"] = dialog.choose_finish(res)
        except GLib.Error:
            result["choice"] = -1
        loop.quit()

    dialog.choose(None, None, _on_response, None)
    loop.run()
    return result["choice"]

def _check_init_system() -> bool:
                                                               
    try:
        libwx.check_system()
        return True
    except libwx.LibwxInitError as exc:
        dialog = Gtk.AlertDialog()
        dialog.set_message(tr("unsupported_init_title"))
        dialog.set_detail(str(exc))
        dialog.set_buttons([tr("btn_ok")])
        dialog.set_modal(True)
        _run_dialog(dialog)
        return False

def _check_desktop_environment() -> bool:
\
\
\
\
       
    try:
        wayland_display = os.environ.get("WAYLAND_DISPLAY", "")
        xdg_session_type = os.environ.get("XDG_SESSION_TYPE", "").lower()
        on_wayland = bool(wayland_display) or xdg_session_type == "wayland"
        if on_wayland:
            return True

        supported = {"lxqt", "xfce", "mate", "cinnamon", "x-cinnamon"}
        current_de = ""
        for var in ("XDG_CURRENT_DESKTOP", "DESKTOP_SESSION", "XDG_SESSION_DESKTOP"):
            val = os.environ.get(var, "").lower().strip()
            if val:
                current_de = val.split(":")[0].strip()
                break

        de_normalized = current_de.replace("x-cinnamon", "cinnamon")
        if de_normalized in supported:
            return True

        de_display = current_de.upper() if current_de else "?"
        dialog = Gtk.AlertDialog()
        dialog.set_message(tr("unsupported_de_title", de=de_display))
        dialog.set_detail(tr("unsupported_de_body"))
        dialog.set_buttons([tr("btn_quit"), tr("btn_continue_anyway")])
        dialog.set_cancel_button(0)
        dialog.set_default_button(1)
        dialog.set_modal(True)

        choice = _run_dialog(dialog)
        return choice == 1
    except Exception as exc:
                                                                        
        print(f"[main] No se pudo validar el entorno de escritorio: {exc}",
              file=sys.stderr, flush=True)
        return True

def main():
    if not _check_init_system():
        sys.exit(1)

    libwx.ensure_dirs()

    if not _check_desktop_environment():
        sys.exit(0)

    app = FigaroStoreApplication()
    ret = app.run(sys.argv)
    sys.exit(ret)

if __name__ == "__main__":
    main()
