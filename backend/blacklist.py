                                    
from __future__ import annotations

import fnmatch
from pathlib import Path
from typing import List, Optional

from .models import Package, PackageSource

_DATA_DIR = Path(__file__).parent.parent / "data"

_BLACKLIST_PATH      = _DATA_DIR / "blacklist.kn"
                
_BLACKLIST_XBPS_PATH = _DATA_DIR / "blacklist_xbps.kn"
               
_BLACKLIST_APT_PATH  = _DATA_DIR / "blacklist_apt.kn"

_rules_name: List[str] = []
_rules_id:   List[str] = []
_rules_cat:  List[str] = []
_loaded      = False
_mtime: Optional[float] = None

_xbps_rules_name: List[str] = []
_xbps_loaded      = False
_xbps_mtime: Optional[float] = None

_apt_rules_name: List[str] = []
_apt_loaded      = False
_apt_mtime: Optional[float] = None

def _parse_file(path: Path) -> tuple[List[str], List[str], List[str]]:
                                                                                           
    names: List[str] = []
    ids:   List[str] = []
    cats:  List[str] = []
    try:
        with open(path, "r", encoding="utf-8") as f:
            for raw in f:
                line = raw.strip()
                if not line or line.startswith("#"):
                    continue
                if line.startswith("name:"):
                    p = line[5:].strip().lower()
                    if p:
                        names.append(p)
                elif line.startswith("id:"):
                    p = line[3:].strip().lower()
                    if p:
                        ids.append(p)
                elif line.startswith("cat:"):
                    c = line[4:].strip().lower()
                    if c:
                        cats.append(c)
    except OSError as e:
        print(f"[blacklist] Could not read {path}: {e}")
    return names, ids, cats

def _load() -> None:
                                                   
    global _loaded, _mtime, _rules_name, _rules_id, _rules_cat

    if not _BLACKLIST_PATH.exists():
        _loaded = True
        return

    try:
        mtime = _BLACKLIST_PATH.stat().st_mtime
    except OSError:
        _loaded = True
        return

    if _loaded and mtime == _mtime:
        return

    _mtime = mtime
    _rules_name, _rules_id, _rules_cat = _parse_file(_BLACKLIST_PATH)
    _loaded = True

def _load_xbps() -> None:
                                                                  
    global _xbps_loaded, _xbps_mtime, _xbps_rules_name

    if not _BLACKLIST_XBPS_PATH.exists():
        _xbps_loaded = True
        return

    try:
        mtime = _BLACKLIST_XBPS_PATH.stat().st_mtime
    except OSError:
        _xbps_loaded = True
        return

    if _xbps_loaded and mtime == _xbps_mtime:
        return

    _xbps_mtime = mtime
    _xbps_rules_name, _, _ = _parse_file(_BLACKLIST_XBPS_PATH)
    _xbps_loaded = True

def _load_apt() -> None:
                                                                
    global _apt_loaded, _apt_mtime, _apt_rules_name

    if not _BLACKLIST_APT_PATH.exists():
        _apt_loaded = True
        return

    try:
        mtime = _BLACKLIST_APT_PATH.stat().st_mtime
    except OSError:
        _apt_loaded = True
        return

    if _apt_loaded and mtime == _apt_mtime:
        return

    _apt_mtime = mtime
    _apt_rules_name, _, _ = _parse_file(_BLACKLIST_APT_PATH)
    _apt_loaded = True

def _matches_any(value: str, patterns: List[str]) -> bool:
    v = value.lower()
    return any(fnmatch.fnmatch(v, p) for p in patterns)

def is_blacklisted(pkg: Package) -> bool:
                                                                                  
    if pkg.source == PackageSource.XBPS:
        return _is_blacklisted_xbps(pkg)
    if pkg.source == PackageSource.APT:
        return _is_blacklisted_apt(pkg)
    return _is_blacklisted_flatpak(pkg)

def _is_blacklisted_xbps(pkg: Package) -> bool:
\
\
\
                                                 
    _load()
    _load_xbps()
    if _rules_name and _matches_any(pkg.name, _rules_name):
        return True
    if _xbps_rules_name and _matches_any(pkg.name, _xbps_rules_name):
        return True
    return False

def _is_blacklisted_apt(pkg: Package) -> bool:
\
                                                                         
    _load()
    _load_apt()
    if _rules_name and _matches_any(pkg.name, _rules_name):
        return True
    if _apt_rules_name and _matches_any(pkg.name, _apt_rules_name):
        return True
    return False

def _is_blacklisted_flatpak(pkg: Package) -> bool:
                                                     
    _load()

    if _rules_name and _matches_any(pkg.name, _rules_name):
        return True

    if _rules_id and _matches_any(pkg.id, _rules_id):
        return True

    if _rules_id and pkg.appstream_id and _matches_any(pkg.appstream_id, _rules_id):
        return True

    if pkg.appstream_id and pkg.appstream_id.count(".") >= 4:
        return True

    if _rules_cat and pkg.category.lower() in _rules_cat:
        return True

    return False

def filter_packages(packages: List[Package]) -> List[Package]:
                                                                  
    return [p for p in packages if not is_blacklisted(p)]

def blacklist_path() -> Path:
                                                        
    return _BLACKLIST_PATH

def blacklist_xbps_path() -> Path:
                                                     
    return _BLACKLIST_XBPS_PATH

def blacklist_apt_path() -> Path:
                                                    
    return _BLACKLIST_APT_PATH
