                                   
from __future__ import annotations

import os
import shutil
import subprocess

LIBWX_VERSION = "1.0.0"
LIBWX_REQUIRED_INITS = ("systemd", "runit")

class LibwxInitError(RuntimeError):
                                                                              
    def __init__(self, detected_init: str):
        self.detected_init = detected_init
        super().__init__(
            f"Init system incompatible: '{detected_init}'.\n"
            f"libwx requiere systemd o runit para funcionar.\n"
            f"Los sistemas con OpenRC no están soportados."
        )

def _probe_systemd() -> bool:
                                                               
    if os.path.isdir("/run/systemd/system"):
        return True
                                                                      
    if shutil.which("systemctl"):
        try:
            r = subprocess.run(
                ["systemctl", "is-system-running"],
                capture_output=True, text=True, timeout=3,
            )
                                                                    
            if r.returncode in (0, 1):
                return True
        except (subprocess.TimeoutExpired, FileNotFoundError):
            pass
    return False

def _probe_runit() -> bool:
                                                                           
    if os.path.isdir("/run/runit"):
        return True
                                                       
    if shutil.which("sv") and shutil.which("runsv"):
        return True
                                               
    if os.path.exists("/etc/runit/reboot"):
        return True
    return False

def _probe_openrc() -> bool:
                                                   
    if os.path.isdir("/run/openrc"):
        return True
                                     
    if shutil.which("openrc-run") or shutil.which("rc-service"):
        return True
                                                                 
    if os.path.isfile("/sbin/openrc"):
        return True
    return False

def detect_init() -> str:
\
\
\
\
\
       
    if _probe_systemd():
        return "systemd"
    if _probe_runit():
        return "runit"
    if _probe_openrc():
        return "openrc"
    return "unknown"

def check_system() -> str:
\
\
\
\
\
\
\
\
       
    init = detect_init()
    if init not in LIBWX_REQUIRED_INITS:
        raise LibwxInitError(init)
    return init

def get_version() -> str:
                                       
    return LIBWX_VERSION

def get_data_dir() -> str:
                                                                
    xdg = os.environ.get("XDG_DATA_HOME", os.path.expanduser("~/.local/share"))
    return os.path.join(xdg, "figaro-store")

def get_cache_dir() -> str:
                                                                 
    xdg = os.environ.get("XDG_CACHE_HOME", os.path.expanduser("~/.cache"))
    return os.path.join(xdg, "figaro-store")

def get_config_dir() -> str:
                                                                  
    xdg = os.environ.get("XDG_CONFIG_HOME", os.path.expanduser("~/.config"))
    return os.path.join(xdg, "figaro-store")

def ensure_dirs() -> None:
                                                            
    for d in (get_data_dir(), get_cache_dir(), get_config_dir()):
        os.makedirs(d, exist_ok=True)
