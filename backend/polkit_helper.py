                                            
from __future__ import annotations
import subprocess
import shutil
import os
import sys
from typing import Optional

POLKIT_ACTION_APT_INSTALL    = "org.figaro.store.apt.install"
POLKIT_ACTION_APT_REMOVE     = "org.figaro.store.apt.remove"
POLKIT_ACTION_APT_REFRESH    = "org.figaro.store.apt.refresh"
POLKIT_ACTION_FLATPAK_SYSTEM = "org.freedesktop.Flatpak.app-install"

class PolkitError(Exception):
    pass

_GUI_SUDO_TOOLS = [
    "pkexec",                                    
    "gksu",                               
    "gksudo",                               
    "kdesudo",                      
    "sudo",                        
    "doas",                           
]

def _find_privilege_tool() -> Optional[str]:
                                                               
    for tool in _GUI_SUDO_TOOLS:
        path = shutil.which(tool)
        if path:
            return path
    return None

def _try_dbus_polkit(action_id: str) -> bool:
    try:
        import dbus                
        bus = dbus.SystemBus()
        polkit = bus.get_object(
            "org.freedesktop.PolicyKit1",
            "/org/freedesktop/PolicyKit1/Authority",
        )
        authority = dbus.Interface(
            polkit, dbus_interface="org.freedesktop.PolicyKit1.Authority"
        )
        subject = (
            "unix-process",
            {
                "pid": dbus.UInt32(os.getpid(), variant_level=1),
                "start-time": dbus.UInt64(0, variant_level=1),
            },
        )
        result = authority.CheckAuthorization(
            subject, action_id, {}, dbus.UInt32(1), ""
        )
        return bool(result[0])
    except Exception:
        return False

def request_authorization(action_id: str, description: str = "") -> bool:
    if os.geteuid() == 0:
        return True
    if _try_dbus_polkit(action_id):
        return True

    pkexec = shutil.which("pkexec")
    if pkexec:
        try:
            ret = subprocess.run([pkexec, "true"], capture_output=True, timeout=120)
            if ret.returncode == 0:
                return True
            raise PolkitError(f"Authorization denied for: {action_id}")
        except subprocess.TimeoutExpired:
            raise PolkitError("Authorization timed out.")

    print(
        f"[vera_shop] WARNING: polkit/pkexec not found — proceeding: {action_id}",
        file=sys.stderr,
    )
    return True

def build_privileged_command(binary: str, args: list[str]) -> list[str]:
\
\
\
       
    if os.geteuid() == 0:
        return [binary] + args

    for tool in _GUI_SUDO_TOOLS:
        path = shutil.which(tool)
        if not path:
            continue
        if tool == "pkexec":
            return [path, binary] + args
        if tool in ("gksu", "gksudo", "kdesudo"):
                                                                   
            return [path, "--", binary] + args
        if tool in ("sudo", "doas"):
            return [path, binary] + args

    return [binary] + args
