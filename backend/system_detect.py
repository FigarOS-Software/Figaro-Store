                                                  
from __future__ import annotations
import shutil

def _has(cmd: str) -> bool:
    return bool(shutil.which(cmd))

def has_apt() -> bool:
    return _has("apt-get") and _has("dpkg-query")

def has_xbps() -> bool:
    return _has("xbps-query")

def has_flatpak() -> bool:
    return _has("flatpak")

def show_apt() -> bool:
    return has_apt()

def show_xbps() -> bool:
    return has_xbps()

def show_flatpak() -> bool:
    return has_flatpak()

def apt_visible() -> bool:
\
\
\
\
\
                                                 
    if not has_apt():
        return False
    try:
        import core.settings as app_settings
        return app_settings.get_bool("show_apt")
    except Exception:
        return True

def xbps_visible() -> bool:
\
\
\
\
\
                                                 
    if not has_xbps():
        return False
    try:
        import core.settings as app_settings
        return app_settings.get_bool("show_xbps")
    except Exception:
        return True

def flatpak_visible() -> bool:
\
\
\
\
\
\
                                                            
    if not has_flatpak():
        return False
    try:
        import core.settings as app_settings
        return app_settings.get_bool("show_flatpak")
    except Exception:
        return True

def active_sources() -> list[str]:
                                                                       
    srcs = []
    if show_apt():     srcs.append("apt")
    if show_flatpak(): srcs.append("flatpak")
    if show_xbps():    srcs.append("xbps")
    return srcs

def detect_package_manager() -> str:
\
\
\
                                                                      
    if has_xbps():
        return "xbps"
    if has_apt():
        return "apt"
    return "unknown"
