                             
from __future__ import annotations

import json
import select
import shutil
import subprocess
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Iterator, List, Optional
from urllib.request import urlopen, Request
from urllib.error import URLError

from .models import Package, PackageSource, PackageStatus, Task, TaskType, TaskState

_FLATPAK = shutil.which("flatpak")
                                                          
_FLATHUB_API = "https://flathub.org/api/v2"
_FLATHUB_USER_AGENT = (
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/124.0 Safari/537.36"
)

CURATED_IDS = [
    "org.mozilla.firefox",
    "com.spotify.Client",
    "com.discordapp.Discord",
    "org.videolan.VLC",
    "org.gimp.GIMP",
    "org.inkscape.Inkscape",
    "com.obsproject.Studio",
    "org.blender.Blender",
    "org.kde.krita",
    "com.valvesoftware.Steam",
    "org.shotcut.Shotcut",
    "org.gnome.Builder",
    "org.libreoffice.LibreOffice",
    "io.github.celluloid_player.Celluloid",
    "com.github.tchx84.Flatseal",
]

CATEGORY_ICONS = {
    "AudioVideo": "multimedia-player",
    "Audio":      "audio-x-generic",
    "Video":      "video-x-generic",
    "Development":"utilities-terminal",
    "Education":  "applications-science",
    "Game":       "applications-games",
    "Graphics":   "applications-graphics",
    "Network":    "network-workgroup",
    "Office":     "libreoffice-writer",
    "Science":    "applications-science",
    "Settings":   "preferences-system",
    "System":     "applications-system",
    "Utility":    "utilities-file-archiver",
}

_FLATHUB_CATEGORY_MAP = {
    "Network":    "Internet",
    "AudioVideo": "Multimedia",
    "Audio":      "Multimedia",
    "Video":      "Multimedia",
    "Game":       "Games",
    "Graphics":   "Graphics",
    "Development":"Development",
    "Utility":    "Utilities",
    "Science":    "Science",
    "Education":  "Education",
    "Office":     "Office",
    "Settings":   "System",
    "System":     "System",
}

def _configured_remote() -> str:
\
\
\
\
\
\
       
    try:
        import core.settings as app_settings
        remote = app_settings.get("flatpak_remote", "flathub")
        return remote if remote else "flathub"
    except Exception:
        return "flathub"

def _flatpak_available() -> bool:
    return bool(_FLATPAK)

_NETWORK_DEAD_UNTIL: float = 0.0
_NETWORK_DEAD_COOLDOWN = 60

def _network_looks_dead() -> bool:
    import time
    return time.monotonic() < _NETWORK_DEAD_UNTIL

def _mark_network_dead():
    global _NETWORK_DEAD_UNTIL
    import time
    _NETWORK_DEAD_UNTIL = time.monotonic() + _NETWORK_DEAD_COOLDOWN

def _mark_network_alive():
    global _NETWORK_DEAD_UNTIL
    _NETWORK_DEAD_UNTIL = 0.0

def _fetch_json(url: str, timeout: int = 4) -> Optional[dict | list]:
    if _network_looks_dead():
        return None
    try:
        req = Request(url, headers={"User-Agent": _FLATHUB_USER_AGENT})
        with urlopen(req, timeout=timeout) as resp:
            data = json.loads(resp.read().decode())
            _mark_network_alive()
            return data
    except URLError as e:
        print(f"[flatpak] URLError fetching {url}: {e}", flush=True)
        if "timed out" in str(e).lower() or "handshake" in str(e).lower():
            _mark_network_dead()
        return None
    except json.JSONDecodeError as e:
        print(f"[flatpak] JSONDecodeError fetching {url}: {e}", flush=True)
        return None
    except Exception as e:
                                                               
        print(f"[flatpak] Unexpected error fetching {url}: {type(e).__name__}: {e}", flush=True)
        if "timed out" in str(e).lower() or "timeout" in type(e).__name__.lower():
            _mark_network_dead()
        return None

def _normalize_categories(data: dict) -> list[str]:
\
                                                                    
    raw = data.get("categories", [])
    cats: list[str] = []
    for c in raw:
        if isinstance(c, str):
            cats.append(c)
        elif isinstance(c, dict):
            name = c.get("name", "")
            if name:
                cats.append(str(name))
    return cats

def _app_from_flathub(data: dict, status: PackageStatus = PackageStatus.NOT_INSTALLED) -> Package:
    app_id = data.get("flatpakAppId", data.get("app_id", data.get("id", "unknown")))
    name = data.get("name", app_id.split(".")[-1].capitalize())
    summary = data.get("summary", "")
    description = data.get("description", summary)
    icon_url = data.get("icon", data.get("iconUrl", ""))
    developer = data.get("developerName", data.get("developer_name", data.get("developer", "")))
    version = data.get("currentReleaseVersion", data.get("version", ""))
    categories = _normalize_categories(data)
    category = categories[0] if categories else "Other"
                                                       
    category = _FLATHUB_CATEGORY_MAP.get(category, category)
    size_bytes = data.get("downloadSize", data.get("size", 0))
    rating = float(data.get("rating", 0))
    website = data.get("website", "")
    license_ = data.get("projectLicense", data.get("license", ""))
    screenshots = [
        s.get("imgMobileUrl", s.get("imgDesktopUrl", s.get("url", "")))
        for s in data.get("screenshots", [])[:5]
    ]
                                                                                
    category_icon = CATEGORY_ICONS.get(category, "package-x-generic")
    icon_name = app_id                                                        
    return Package(
        id=f"flatpak:{app_id}",
        name=name,
        summary=summary,
        description=description,
        version=version,
        source=PackageSource.FLATPAK,
        status=status,
        icon_name=icon_name,
        icon_url=icon_url,
        category=category,
        size_bytes=size_bytes,
        developer=developer,
        website=website,
        license=license_,
        rating=rating,
        screenshots=screenshots,
        appstream_id=app_id,
        featured=bool(data.get("featured", False)),
                                                                             
        tags=[f"_category_icon:{category_icon}"],
    )

def _installed_ids() -> set[str]:
    if not _FLATPAK:
        return set()
    try:
        r = subprocess.run(
            [_FLATPAK, "list", "--app", "--columns=application"],
            capture_output=True, text=True, timeout=10,
        )
        return {line.strip() for line in r.stdout.splitlines() if line.strip()}
    except Exception:
        return set()

def _search_via_cli(query: str, limit: int = 200) -> List[Package]:
                                                                                   
    if not _FLATPAK:
        return []

    try:
                                                                           
        r = subprocess.run(
            [_FLATPAK, "search",
             "--columns=name,description,application,version",
             query],
            capture_output=True, text=True, timeout=15,
        )
    except Exception as e:
        print(f"[flatpak] Error en CLI search: {e}")
        return []

    installed = _installed_ids()
    packages = []

    for line in r.stdout.splitlines():
        line = line.strip()
        if not line:
            continue
                         
        if line.lower().startswith("name\t"):
            continue

        parts = line.split("\t")
        if len(parts) < 3:
            continue

        name        = parts[0].strip()
        description = parts[1].strip() if len(parts) > 1 else ""
        app_id      = parts[2].strip() if len(parts) > 2 else ""
        version     = parts[3].strip() if len(parts) > 3 else ""

        if not app_id or not name:
            continue

        if app_id.count(".") >= 4:
            continue

        _lower_id = app_id.lower()
        if any(tok in _lower_id for tok in (
            ".plugin.", ".codec.", ".locale.", ".debug.",
            ".sources.", ".baseapp.", ".extension.", ".runtime.",
        )):
            continue

        if any(p.appstream_id == app_id for p in packages):
            continue

        status = PackageStatus.INSTALLED if app_id in installed else PackageStatus.NOT_INSTALLED

        icon_url = (
            f"https://dl.flathub.org/repo/appstream/x86_64/icons/128x128/{app_id}.png"
        )

        packages.append(Package(
            id=f"flatpak:{app_id}",
            name=name,
            summary=description[:120] if description else f"{name} app",
            description=description,
            version=version,
            source=PackageSource.FLATPAK,
            status=status,
            icon_name="package-x-generic",
            icon_url=icon_url,
            appstream_id=app_id,
            category="Other",
        ))

        if len(packages) >= limit:
            break

    return packages

def search(query: str, limit: int = 200) -> List[Package]:
                                                   
    return _search_via_cli(query, limit)

def get_featured(limit: int = 12) -> List[Package]:
                                                                        
    if not _flatpak_available():
        return []

    installed = _installed_ids()
    ids = CURATED_IDS[:limit]

    if not _network_looks_dead():
        probe = _fetch_json(f"{_FLATHUB_API}/appstream/{ids[0]}", timeout=3)
        if probe is None and not _network_looks_dead():
                                                                     
            _mark_network_dead()

    results: dict[str, Optional[Package]] = {}

    with ThreadPoolExecutor(max_workers=min(8, len(ids)) or 1) as pool:
        future_to_id = {
            pool.submit(get_details, app_id, installed): app_id
            for app_id in ids
        }
        for future in as_completed(future_to_id):
            app_id = future_to_id[future]
            try:
                results[app_id] = future.result()
            except Exception as e:
                print(f"[flatpak] get_featured: error obteniendo {app_id!r}: {e}")
                results[app_id] = None

    packages = []
    for app_id in ids:
        details = results.get(app_id)
        if details:
            details.status = (
                PackageStatus.INSTALLED if app_id in installed
                else PackageStatus.NOT_INSTALLED
            )
                                                                          
            details.featured = True
            packages.append(details)
        else:
                                                                      
            print(f"[flatpak] get_featured: sin datos reales para {app_id!r} "
                  f"(sin red y no instalada) — se omite en vez de rellenar con nombre inventado")

    return packages

def get_details(app_id: str, installed_ids: set[str] | None = None) -> Optional[Package]:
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
       
    if installed_ids is None:
        installed_ids = _installed_ids()

    data = _fetch_json(f"{_FLATHUB_API}/appstream/{app_id}")
    if data and data.get("name"):
        status = (
            PackageStatus.INSTALLED if app_id in installed_ids
            else PackageStatus.NOT_INSTALLED
        )
        return _app_from_flathub(data, status=status)

    if not _FLATPAK:
        return None
    try:
        r = subprocess.run(
            [_FLATPAK, "info", app_id],
            capture_output=True, text=True, timeout=10,
        )
        if r.returncode != 0:
            return None

        info = {}
        for line in r.stdout.splitlines():
            if ":" in line:
                key, value = line.split(":", 1)
                info[key.strip().lower()] = value.strip()

        name = info.get("name", app_id.split(".")[-1].capitalize())
        summary = info.get("description", info.get("title", f"{name} package"))
        version = info.get("version", "")

        status = (
            PackageStatus.INSTALLED if app_id in installed_ids
            else PackageStatus.NOT_INSTALLED
        )

        return Package(
            id=f"flatpak:{app_id}",
            name=name,
            summary=summary[:100] if summary else f"{name} app",
            description=summary,
            version=version,
            source=PackageSource.FLATPAK,
            status=status,
            icon_name="package-x-generic",
            appstream_id=app_id,
            category="Other",
        )
    except Exception as e:
        print(f"[flatpak] Error obteniendo detalles de {app_id}: {e}")
        return None

def list_installed() -> List[Package]:
                                                  
    if not _FLATPAK:
        return []
    try:
        r = subprocess.run(
            [_FLATPAK, "list", "--app",
             "--columns=application,name,version,installation"],
            capture_output=True, text=True, timeout=10,
        )
    except Exception:
        return []

    packages = []
    for line in r.stdout.splitlines():
        parts = line.split("\t")
        if len(parts) < 2:
            continue
        app_id = parts[0].strip()
        name = parts[1].strip() if len(parts) > 1 else app_id
        version = parts[2].strip() if len(parts) > 2 else ""
        icon_url = (
            f"https://dl.flathub.org/repo/appstream/x86_64/icons/128x128/{app_id}.png"
        )
        packages.append(Package(
            id=f"flatpak:{app_id}",
            name=name,
            summary="",
            version=version,
            source=PackageSource.FLATPAK,
            status=PackageStatus.INSTALLED,
            icon_name="package-x-generic",
            icon_url=icon_url,
            appstream_id=app_id,
        ))
    return packages

def list_updates() -> List[Package]:
                                              
    if not _FLATPAK:
        return []
    try:
        r = subprocess.run(
            [_FLATPAK, "remote-ls", "--updates", "--app",
             "--columns=application,name,version"],
            capture_output=True, text=True, timeout=20,
        )
    except Exception:
        return []

    packages = []
    for line in r.stdout.splitlines():
        parts = line.split("\t")
        if not parts:
            continue
        app_id = parts[0].strip()
        name = parts[1].strip() if len(parts) > 1 else app_id
        icon_url = (
            f"https://dl.flathub.org/repo/appstream/x86_64/icons/128x128/{app_id}.png"
        )
        packages.append(Package(
            id=f"flatpak:{app_id}",
            name=name,
            summary="Update available",
            source=PackageSource.FLATPAK,
            status=PackageStatus.UPDATE_AVAILABLE,
            icon_name="system-software-update",
            icon_url=icon_url,
            appstream_id=app_id,
        ))
    return packages

def _terminate_proc(proc: subprocess.Popen):
                                                                      
    import os
    import signal
    if proc.poll() is not None:
        return
    try:
        os.killpg(os.getpgid(proc.pid), signal.SIGTERM)
    except Exception:
        try:
            proc.terminate()
        except Exception:
            pass
    try:
        proc.wait(timeout=3)
    except Exception:
        try:
            os.killpg(os.getpgid(proc.pid), signal.SIGKILL)
        except Exception:
            pass

def _stream_output(task: Task, proc: subprocess.Popen) -> Iterator[str]:
\
                                   
    import os
    fd = proc.stdout.fileno()
    buf = b""
    while True:
        if task.cancel_event.is_set():
            _terminate_proc(proc)
            return
        try:
            ready, _, _ = select.select([fd], [], [], 0.2)
        except (OSError, ValueError):
            return
        if not ready:
            continue
        try:
            chunk = os.read(fd, 65536)
        except OSError:
            break
        if not chunk:
            break
        buf += chunk
        while b"\n" in buf:
            line_bytes, buf = buf.split(b"\n", 1)
            yield line_bytes.decode("utf-8", "replace").rstrip()
    if buf:
        yield buf.decode("utf-8", "replace").rstrip()

def run_task(task: Task) -> Iterator[tuple[int, str]]:
\
\
\
\
       
    if not _FLATPAK:
        yield (100, "flatpak not found.")
        task.state = TaskState.FAILED
        return

    app_id = task.package.appstream_id or task.package.name
    remote = _configured_remote()

    if task.task_type == TaskType.INSTALL:
        cmd = [_FLATPAK, "install", "--noninteractive", "-y", remote, app_id]
    elif task.task_type == TaskType.REMOVE:
        cmd = [_FLATPAK, "remove", "--noninteractive", "-y", app_id]
    elif task.task_type == TaskType.REFRESH:
        cmd = [_FLATPAK, "update", "--noninteractive", "-y"]
    else:
        return

    yield (0, f"Starting {task.task_type.value}…")

    try:
        proc = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            bufsize=0,
            start_new_session=True,
        )
    except FileNotFoundError as e:
        yield (100, f"Error: {e}")
        task.state = TaskState.FAILED
        return

    progress = 5
    for line in _stream_output(task, proc):
        task.log_lines.append(line)
        if "Downloading" in line:
            progress = min(progress + 4, 70)
        elif "Installing" in line or "Updating" in line:
            progress = min(progress + 6, 90)
        yield (progress, line)

    if task.cancel_event.is_set():
        task.state = TaskState.CANCELLED
        return

    proc.wait()
    if proc.returncode == 0:
        yield (100, "Done.")
        task.state = TaskState.DONE
    else:
        task.state = TaskState.FAILED
        task.error_message = "\n".join(task.log_lines[-3:])
        yield (100, f"Failed (exit {proc.returncode}): {task.error_message}")

def is_installed(app_id: str) -> bool:
                                                               
    return app_id in _installed_ids()

def is_available() -> bool:
                                          
    return bool(_FLATPAK)

is_flatpak_available = is_available

def get_updates() -> List[dict]:
\
\
       
    if not _FLATPAK:
        return []
    try:
        r = subprocess.run(
            [_FLATPAK, "remote-ls", "--updates", "--app",
             "--columns=application,name,version,branch,arch"],
            capture_output=True, text=True, timeout=20,
        )
    except Exception:
        return []

    installed_versions: dict = {}
    try:
        r2 = subprocess.run(
            [_FLATPAK, "list", "--app", "--columns=application,version"],
            capture_output=True, text=True, timeout=10,
        )
        for ln in r2.stdout.splitlines():
            cols = ln.split("\t", 1)
            if len(cols) == 2:
                installed_versions[cols[0].strip()] = cols[1].strip()
    except Exception:
        pass

    updates = []
    for line in r.stdout.splitlines():
        parts = line.split("\t")
        if len(parts) < 3:
            continue
        app_id  = parts[0].strip()
        name    = parts[1].strip() if len(parts) > 1 else app_id
        new_ver = parts[2].strip() if len(parts) > 2 else "Available"
                                              
        arch    = parts[4].strip() if len(parts) > 4 else ""

        cur_ver = installed_versions.get(app_id, "—") or "—"

        updates.append({
            "name":            app_id,
            "current_version": cur_ver,
            "new_version":     new_ver,
            "type":            "flatpak",
            "arch":            arch,
            "download_size":   0,
            "install_size":    0,
            "repo":            "Flathub",
        })
    return updates

get_flatpak_updates = get_updates
