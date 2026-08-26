                                     
from __future__ import annotations

import configparser
import os
from typing import Optional

_CONFIG_DIR  = os.path.expanduser("~/.config/figaro-store")
_CONFIG_FILE = os.path.join(_CONFIG_DIR, "settings.ini")

def _system_defaults() -> dict:
                                                                            
    try:
        from backend.system_detect import show_xbps, show_apt
        _show_xbps = "true" if show_xbps() else "false"
        _show_apt  = "true" if show_apt() else "false"
    except Exception:
        _show_xbps = _show_apt = "true"                
    return {
        "language":                 "auto",
        "show_flatpak":             "true",
        "show_xbps":                _show_xbps,
        "show_apt":                 _show_apt,
        "flatpak_remote":           "flathub",
        "sidebar_visible":          "true",
                                                                        
        "installed_view":           "list",
                                                           
        "confirm_before_remove":    "true",
                                                                      
        "close_to_tray":            "false",
                                                                             
        "show_dev_packages":        "true",
                                             
        "confirm_before_install":   "false",
    }

_defaults = _system_defaults()

_cfg = configparser.ConfigParser()
_cfg["store"] = dict(_defaults)

def load() -> None:
                                                                           
    if os.path.exists(_CONFIG_FILE):
        try:
            _cfg.read(_CONFIG_FILE, encoding="utf-8")
        except Exception as exc:
            print(f"[settings] Warning: could not read settings: {exc}")

def save() -> None:
                                           
    os.makedirs(_CONFIG_DIR, exist_ok=True)
    try:
        with open(_CONFIG_FILE, "w", encoding="utf-8") as f:
            _cfg.write(f)
    except Exception as exc:
        print(f"[settings] Warning: could not save settings: {exc}")

def get(key: str, fallback: Optional[str] = None) -> str:
    if fallback is None:
        fallback = _defaults.get(key, "")
    return _cfg.get("store", key, fallback=fallback)

def set_value(key: str, value: str) -> None:
    if "store" not in _cfg:
        _cfg["store"] = {}
    _cfg["store"][key] = value

def get_bool(key: str) -> bool:
\
\
\
\
\
\
       
    try:
        return _cfg.getboolean("store", key, fallback=_defaults.get(key, "true") == "true")
    except (ValueError, KeyError):
        default = _defaults.get(key, "true")
        return default == "true"

def set_bool(key: str, value: bool) -> None:
    set_value(key, "true" if value else "false")

load()

def load_config() -> dict:
                                                         
    load()
    return dict(_cfg["store"]) if "store" in _cfg else {}

def save_config(cfg: dict) -> None:
                                          
    for k, v in cfg.items():
        set_value(k, str(v))
    save()
