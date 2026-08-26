                                              
from __future__ import annotations

import os
import time
import unicodedata
from typing import List, Optional, Dict

from backend.models import Package, PackageSource, PackageStatus

_DATA_DIR          = os.path.dirname(os.path.dirname(__file__))
_CATALOG_XBPS_PATH = os.path.join(_DATA_DIR, "data", "catalog_xbps.kn")
_CATALOG_APT_PATH  = os.path.join(_DATA_DIR, "data", "catalog_apt.kn")

_FLATPAK_CURATED_CACHE: List[Package] = []
_FLATPAK_CURATED_CACHE_TS: float = 0.0
_FLATPAK_CURATED_TTL = 300

def _parse_kn(path: str) -> List[dict]:
\
\
\
       
    apps: List[dict] = []
    current: Optional[dict] = None

    with open(path, "r", encoding="utf-8") as f:
        for raw_line in f:
            line = raw_line.strip()
            if not line or line.startswith("#"):
                continue
            if line == "[app]":
                current = {}
                continue
            if line == "---":
                if current:
                    apps.append(current)
                current = None
                continue
            if current is not None and "=" in line:
                key, _, value = line.partition("=")
                current[key.strip()] = value.strip()

    return apps

def _make_package(d: dict, lang: str = "es") -> Package:
                                                
    raw_src = d.get("source", "xbps").lower()
    if raw_src == "flatpak":
        source = PackageSource.FLATPAK
    elif raw_src == "apt":
        source = PackageSource.APT
    else:
        source = PackageSource.XBPS

    if lang.startswith("es") and "summary" in d:
        summary = d["summary"]
    elif "summary_en" in d:
        summary = d["summary_en"]
    else:
        summary = d.get("summary", "")

    appstream_id = d.get("appstream_id", "")

    icon_url = d.get("icon_url", "")
    if raw_src == "flatpak" and not icon_url and appstream_id:
        icon_url = (
            f"https://dl.flathub.org/repo/appstream/x86_64/icons/128x128/{appstream_id}.png"
        )

    try:
        size_bytes = int(d.get("size_bytes", "0"))
    except ValueError:
        size_bytes = 0

    app_id = d.get("id", f"{raw_src}:{d.get('name', '?')}")

    pkgname = d.get("pkgname", "")
    if not pkgname and ":" in app_id:
        pkgname = app_id.split(":", 1)[1]

    return Package(
        id=app_id,
        name=d.get("name", "Unknown"),
        summary=summary,
        description=d.get("description", ""),
        version=d.get("version", ""),
        source=source,
        status=PackageStatus.NOT_INSTALLED,
        icon_name=d.get("icon", "application-x-executable"),
        icon_url=icon_url,
        category=d.get("category", "Other"),
        size_bytes=size_bytes,
        appstream_id=appstream_id,
        developer=d.get("developer", ""),
        website=d.get("website", ""),
        license=d.get("license", ""),
        rating=float(d.get("rating", "0")),
        tags=d.get("tags", "").split(",") if d.get("tags") else [],
        featured=d.get("featured", "false").lower() == "true",
        top_app=d.get("top_app", "false").lower() == "true",
        pkgname=pkgname,
    )

def _norm(text: str) -> str:
                                                         
    nfkd = unicodedata.normalize("NFKD", text)
    ascii_text = "".join(c for c in nfkd if not unicodedata.combining(c))
    return " ".join(ascii_text.lower().split())

class CatalogIndex:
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
       
    def __init__(self, lang: str = "es"):
        self._lang = lang
        self._all: List[Package] = []
        self._by_id: Dict[str, Package] = {}
                                                                   
        self._token_index: Dict[str, List[str]] = {}
        self._by_category: Dict[str, List[Package]] = {}
        self._featured: List[Package] = []
        self._top_apps: List[Package] = []
        self._loaded = False

    def _ensure_loaded(self):
        if self._loaded:
            return

        raw_all: List[dict] = []

        for path, kn_name in ((_CATALOG_XBPS_PATH, "catalog_xbps.kn"),
                               (_CATALOG_APT_PATH, "catalog_apt.kn")):
            if os.path.exists(path):
                try:
                    raw_all.extend(_parse_kn(path))
                except Exception as exc:
                    print(f"[catalog] Warning: could not load {kn_name}: {exc}")
            else:
                print(f"[catalog] ERROR: catalog file not found at {path!r} "
                      f"(__file__ of this module resolves to {os.path.abspath(__file__)!r}). "
                      f"Los paquetes de {kn_name} no aparecerán hasta que ese archivo exista en esa ruta.")

        if not raw_all:
            self._loaded = True
            return

        seen_ids: set = set()
        for d in raw_all:
            pkg_id = d.get("id", "")
            if pkg_id in seen_ids:
                continue
            seen_ids.add(pkg_id)

            pkg = _make_package(d, self._lang)
            self._all.append(pkg)
            self._by_id[pkg.id] = pkg

            cat = pkg.category or "Other"
            self._by_category.setdefault(cat, []).append(pkg)

            if d.get("featured", "false").lower() == "true":
                self._featured.append(pkg)

            if d.get("top_app", "false").lower() == "true":
                self._top_apps.append(pkg)

            searchable = " ".join([
                pkg.name,
                pkg.summary,
                pkg.category,
                pkg.developer,
                " ".join(pkg.tags),
                d.get("summary_en", ""),
            ])
            for token in _norm(searchable).split():
                for prefix_len in range(1, len(token) + 1):
                    prefix = token[:prefix_len]
                    ids = self._token_index.setdefault(prefix, [])
                    if pkg.id not in ids:
                        ids.append(pkg.id)

        self._loaded = True

    def by_id(self, pkg_id: str) -> Optional[Package]:
                                                                             
        self._ensure_loaded()
        return self._by_id.get(pkg_id)

    def all_packages(self) -> List[Package]:
                                            
        self._ensure_loaded()
        return list(self._all)

    def featured(self) -> List[Package]:
                                                      
        self._ensure_loaded()
        return list(self._featured)

    def top_apps(self) -> List[Package]:
                                                                             
        self._ensure_loaded()
        return list(self._top_apps)

    def by_category(self, category: str) -> List[Package]:
                                               
        self._ensure_loaded()
        return list(self._by_category.get(category, []))

    def categories(self) -> List[str]:
                                                  
        self._ensure_loaded()
        return sorted(self._by_category.keys())

    def search(self, query: str, limit: int = 50) -> List[Package]:
\
\
\
\
           
        self._ensure_loaded()
        if not query.strip():
            return list(self._all[:limit])

        terms = _norm(query).split()
        if not terms:
            return []

        candidates: Optional[set] = None
        for term in terms:
            ids = set(self._token_index.get(term, []))
            candidates = ids if candidates is None else candidates & ids

        if not candidates:
            return []

        results = [self._by_id[pid] for pid in candidates if pid in self._by_id]
        results.sort(key=lambda p: (
            0 if _norm(p.name).startswith(_norm(terms[0])) else 1,
            len(p.name),
        ))
        return results[:limit]

_INDEX: Optional[CatalogIndex] = None

def get_index(lang: str = "es") -> CatalogIndex:
                                                                                
    global _INDEX
    if _INDEX is None or _INDEX._lang != lang:
        _INDEX = CatalogIndex(lang)
    return _INDEX

def _flatpak_curated(lang: str = "es") -> List[Package]:
                                                                    
    global _FLATPAK_CURATED_CACHE, _FLATPAK_CURATED_CACHE_TS

    now = time.monotonic()
    if _FLATPAK_CURATED_CACHE and (now - _FLATPAK_CURATED_CACHE_TS) < _FLATPAK_CURATED_TTL:
        return _FLATPAK_CURATED_CACHE

    try:
        from backend import flatpak_backend
        result = flatpak_backend.get_featured(limit=20)
        _FLATPAK_CURATED_CACHE = result
        _FLATPAK_CURATED_CACHE_TS = now
        return result
    except Exception as exc:
        print(f"[catalog] Warning: could not load curated flatpak apps: {exc}")
        return _FLATPAK_CURATED_CACHE

def load_catalog(lang: str = "es") -> List[Package]:
\
\
\
\
\
\
       
    try:
        from backend.system_detect import show_xbps, show_apt, flatpak_visible
        _show_xbps    = show_xbps()
        _show_apt     = show_apt()
        _show_flatpak = flatpak_visible()
    except Exception:
        _show_xbps = _show_apt = _show_flatpak = True                              

    pkgs = [
        p for p in get_index(lang).all_packages()
        if (p.source == PackageSource.XBPS and _show_xbps)
        or (p.source == PackageSource.APT  and _show_apt)
    ]
    if _show_flatpak:
        pkgs = pkgs + _flatpak_curated(lang)

    from backend.blacklist import filter_packages
    return filter_packages(pkgs)

def load_featured(lang: str = "es") -> List[Package]:
                                                                                 
    try:
        from backend.system_detect import show_xbps, show_apt, flatpak_visible
        _show_xbps    = show_xbps()
        _show_apt     = show_apt()
        _show_flatpak = flatpak_visible()
    except Exception:
        _show_xbps = _show_apt = _show_flatpak = True

    pkgs = [
        p for p in get_index(lang).featured()
        if (p.source == PackageSource.XBPS and _show_xbps)
        or (p.source == PackageSource.APT  and _show_apt)
    ]
    if _show_flatpak:
                                                                    
        pkgs = pkgs + [p for p in _flatpak_curated(lang) if p.featured]

    from backend.blacklist import filter_packages
    return filter_packages(pkgs)

def search_catalog(query: str, lang: str = "es", limit: int = 50) -> List[Package]:
\
\
\
                                        
    try:
        from backend.system_detect import show_xbps, show_apt, flatpak_visible
        _show_xbps    = show_xbps()
        _show_apt     = show_apt()
        _show_flatpak = flatpak_visible()
    except Exception:
        _show_xbps = _show_apt = _show_flatpak = True

    results: List[Package] = []
    if _show_xbps or _show_apt:
        static_hits = get_index(lang).search(query, limit=limit * 2)
        results.extend([
            p for p in static_hits
            if (p.source == PackageSource.XBPS and _show_xbps)
            or (p.source == PackageSource.APT  and _show_apt)
        ])
    if _show_flatpak:
        try:
            from backend import flatpak_backend
            results.extend(flatpak_backend.search(query, limit=limit))
        except Exception as exc:
            print(f"[catalog] Warning: flatpak search failed: {exc}")

    from backend.blacklist import filter_packages
    return filter_packages(results)[:limit]

def enrich_with_installed_status(packages: List[Package]) -> List[Package]:
\
\
\
\
\
\
\
       
    flatpak_ids: set = set()
    xbps_ids:    set = set()
    apt_ids:     set = set()

    flatpak_names: set = set()
    xbps_names:    set = set()
    apt_names:     set = set()

    try:
        from backend import flatpak_backend
        for p in flatpak_backend.list_installed():
            flatpak_ids.add(p.id)
            flatpak_names.add(p.name.lower())
            if p.appstream_id:
                flatpak_ids.add(f"flatpak:{p.appstream_id}")
    except Exception:
        pass

    try:
        from backend import xbps_backend
        for p in xbps_backend.list_installed():
            xbps_ids.add(p.id)
            xbps_names.add(p.name.lower())
    except Exception:
        pass

    try:
        from backend import apt_backend
        for p in apt_backend.list_installed():
            apt_ids.add(p.id)
            apt_names.add(p.name.lower())
    except Exception:
        pass

    from backend.models import PackageSource, PackageStatus

    for pkg in packages:
        if pkg.source == PackageSource.FLATPAK:
            installed = pkg.id in flatpak_ids or pkg.name.lower() in flatpak_names
        elif pkg.source == PackageSource.XBPS:
            real_name = (pkg.pkgname or pkg.name).lower()
            installed = pkg.id in xbps_ids or real_name in xbps_names
        elif pkg.source == PackageSource.APT:
            real_name = (pkg.pkgname or pkg.name).lower()
            installed = pkg.id in apt_ids or real_name in apt_names
        else:
            installed = False

        if installed:
            pkg.status = PackageStatus.INSTALLED

    return packages
