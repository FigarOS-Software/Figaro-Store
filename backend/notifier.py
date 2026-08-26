                            
from __future__ import annotations

import subprocess
import shutil
from typing import Optional

from core.i18n import tr

_NOTIFY_SEND = shutil.which("notify-send")
_APP_NAME = "Figaro Store"

_app = None

def set_app(app) -> None:
                                                                                  
    global _app
    _app = app

def notify(title: str, body: str, icon: str = "dialog-information") -> None:
\
\
\
\
       
    if _app is not None:
        try:
            from gi.repository import Gio
            notification = Gio.Notification.new(title)
            notification.set_body(body)
            try:
                notification.set_icon(Gio.ThemedIcon.new(icon))
            except Exception:
                pass
            _app.send_notification(None, notification)
            return
        except Exception:
            pass

    if _NOTIFY_SEND:
        try:
            args = [_NOTIFY_SEND, "-a", _APP_NAME, "-i", icon, "-t", "5000", title, body]
            subprocess.Popen(args, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except Exception:
            pass

_PACKAGE_ICON_NAMES = [
    "package-x-generic",
    "package",
    "application-x-deb",
    "system-software-install",
    "gnome-package",
    "box",
]

def _package_icon() -> str:
\
\
\
                             
    try:
        from .store import _icon_theme
        theme = _icon_theme()
        for name in _PACKAGE_ICON_NAMES:
            if theme.has_icon(name):
                return name
    except Exception:
        pass
    return _PACKAGE_ICON_NAMES[0]

def notify_task_done(pkg_name: str, task_type_value: str, success: bool) -> None:
\
\
\
\
                                                                 
    if task_type_value == "Remove":
        ok_title = tr("notif_removed_title", name=pkg_name)
        ok_body = tr("notif_removed_body")
        fail_title = tr("notif_remove_failed_title", name=pkg_name)
    else:
        ok_title = tr("notif_installed_title", name=pkg_name)
        ok_body = tr("notif_installed_body")
        fail_title = tr("notif_install_failed_title", name=pkg_name)

    if success:
        notify(ok_title, ok_body, icon=_package_icon())
    else:
        notify(fail_title, tr("notif_failed_body"), icon="dialog-error")
