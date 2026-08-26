                                          
from __future__ import annotations

import os
import re
import select
import signal
import shutil
import subprocess
from typing import Iterator, List, Optional

from core.i18n import tr
from .models import Package, PackageSource, PackageStatus, Task, TaskType, TaskState

_XBPS_QUERY   = shutil.which("xbps-query")
_XBPS_INSTALL = shutil.which("xbps-install")
_XBPS_REMOVE  = shutil.which("xbps-remove")

def xbps_available() -> bool:
    return bool(_XBPS_QUERY)

_ICON_MAP: dict[str, str] = {
    "firefox":      "firefox",
    "chromium":     "chromium",
    "vlc":          "vlc",
    "gimp":         "gimp",
    "inkscape":     "inkscape",
    "libreoffice":  "libreoffice-writer",
    "vscode":       "com.visualstudio.code",
    "vim":          "vim",
    "neovim":       "nvim",
    "git":          "git",
    "python3":      "python3",
    "nodejs":       "nodejs",
    "obs":          "com.obsproject.Studio",
    "blender":      "blender",
    "krita":        "krita",
    "htop":         "utilities-system-monitor",
    "bash":         "utilities-terminal",
    "zsh":          "utilities-terminal",
    "curl":         "network-workgroup",
    "wget":         "network-workgroup",
    "mpv":          "mpv",
    "thunderbird":  "thunderbird",
    "telegram":     "telegram",
    "steam":        "steam",
    "wine":         "wine",
    "xfce4":        "xfce-logo",
    "lxqt":         "lxqt",
    "mate":         "mate",
    "cinnamon":     "cinnamon",
}

def _guess_icon(name: str) -> str:
                                                                              
    lower = name.lower()
    for k, v in _ICON_MAP.items():
        if re.search(r"\b{}\b".format(re.escape(k)), lower):
            return v
    return "package-x-generic"

_KEYWORD_CATEGORY_MAP: list[tuple[str, str]] = [
    ("firefox", "Internet"), ("chromium", "Internet"), ("vivaldi", "Internet"),
    ("thunderbird", "Internet"), ("telegram", "Internet"), ("discord", "Internet"),
    ("network", "Internet"), ("curl", "Internet"), ("wget", "Internet"),
    ("vlc", "Multimedia"), ("mpv", "Multimedia"), ("audio", "Multimedia"),
    ("video", "Multimedia"), ("ffmpeg", "Multimedia"), ("spotify", "Multimedia"),
    ("gimp", "Graphics"), ("inkscape", "Graphics"), ("krita", "Graphics"),
    ("blender", "Graphics"),
    ("steam", "Games"), ("wine", "Games"), ("lutris", "Games"),
    ("gcc", "Development"), ("clang", "Development"), ("python", "Development"),
    ("nodejs", "Development"), ("git", "Development"), ("vim", "Development"),
    ("neovim", "Development"), ("vscode", "Development"), ("rust", "Development"),
    ("cargo", "Development"), ("go", "Development"), ("jdk", "Development"),
    ("htop", "Utilities"), ("archive", "Utilities"), ("zip", "Utilities"),
    ("xfce4", "System"), ("lxqt", "System"), ("mate", "System"),
    ("cinnamon", "System"), ("systemd", "System"), ("kernel", "System"),
    ("libreoffice", "Office"), ("office", "Office"),
]

def _guess_category(pkgname: str, short_desc: str) -> str:
    haystack = f"{pkgname} {short_desc}".lower()
    for keyword, category in _KEYWORD_CATEGORY_MAP:
                                                                        
        if re.search(r"\b{}\b".format(re.escape(keyword)), haystack):
            return category
    return "Other"

def _strip_revision(pkgver: str) -> tuple[str, str]:
                                                         
    match = re.match(r"^(.*)-([^-]+)$", pkgver)
    if not match:
        return pkgver, ""
    return match.group(1), match.group(2)

def _parse_query_props(output: str) -> dict[str, str]:
\
                                                                
    lines = [l for l in output.splitlines() if l.strip()]
    return {"_lines": lines}

_SHOW_PROPS = "pkgver,short_desc,homepage,license,maintainer,installed_size,filename-size"

def _run_show(pkgname: str, repository: bool) -> Optional[dict]:
    if not _XBPS_QUERY:
        return None
    args = [_XBPS_QUERY]
    if repository:
        args.append("-R")
    args += ["-p", _SHOW_PROPS, pkgname]
    try:
        r = subprocess.run(args, capture_output=True, text=True, timeout=10)
    except Exception:
        return None
    if r.returncode != 0:
        return None
    values = r.stdout.strip().splitlines()
    keys = _SHOW_PROPS.split(",")
    return dict(zip(keys, values + [""] * (len(keys) - len(values))))

def _package_from_show(pkgname: str, data: dict) -> Package:
    pkgver = data.get("pkgver", pkgname)
    name, version = _strip_revision(pkgver)
    summary = data.get("short_desc", "")
    try:
        size_bytes = int(data.get("installed_size") or data.get("filename-size") or "0")
    except ValueError:
        size_bytes = 0
    return Package(
        id=f"xbps:{name}",
        name=name,
        summary=summary,
        description=summary,
        version=version,
        source=PackageSource.XBPS,
        status=PackageStatus.NOT_INSTALLED,
        icon_name=_guess_icon(name),
        category=_guess_category(name, summary),
        size_bytes=size_bytes,
        developer=data.get("maintainer", ""),
        website=data.get("homepage", ""),
        license=data.get("license", ""),
        pkgname=name,
    )

def search(query: str, limit: int = 200) -> List[Package]:
                                                                   
    if not _XBPS_QUERY:
        return []
    try:
        result = subprocess.run(
            [_XBPS_QUERY, "-Rs", query],
            capture_output=True, text=True, timeout=15,
        )
    except (subprocess.TimeoutExpired, FileNotFoundError):
        return []

    packages: List[Package] = []
    installed_names = _installed_names_set()
                                                                
    for line in result.stdout.strip().splitlines()[:limit]:
        line = line.strip()
        if not line:
            continue
        marker, _, rest = line.partition("]")
        rest = rest.strip()
        if not rest:
            continue
        parts = rest.split(None, 1)
        pkgver = parts[0]
        summary = parts[1].strip() if len(parts) > 1 else ""
        name, version = _strip_revision(pkgver)
        if not name:
            continue
        status = (
            PackageStatus.INSTALLED if name in installed_names
            else PackageStatus.NOT_INSTALLED
        )
        packages.append(Package(
            id=f"xbps:{name}",
            name=name,
            summary=summary,
            description=summary,
            version=version,
            source=PackageSource.XBPS,
            status=status,
            icon_name=_guess_icon(name),
            category=_guess_category(name, summary),
            pkgname=name,
        ))
    return packages

def get_details(pkg_name: str) -> Optional[Package]:
\
                                                       
    data = _run_show(pkg_name, repository=True)
    if not data or not data.get("pkgver"):
        data = _run_show(pkg_name, repository=False)
    if not data or not data.get("pkgver"):
        return None
    pkg = _package_from_show(pkg_name, data)
    if pkg.name in _installed_names_set():
        pkg.status = PackageStatus.INSTALLED
        local = _run_show(pkg_name, repository=False)
        if local and local.get("installed_size"):
            try:
                pkg.size_bytes = int(local["installed_size"])
            except ValueError:
                pass
    return pkg

def _installed_names_set() -> set[str]:
    if not _XBPS_QUERY:
        return set()
    try:
        r = subprocess.run(
            [_XBPS_QUERY, "-l"],
            capture_output=True, text=True, timeout=15,
        )
    except Exception:
        return set()
    names = set()
    for line in r.stdout.splitlines():
                                                    
        parts = line.split(None, 2)
        if len(parts) < 2:
            continue
        pkgver = parts[1]
        name, _ = _strip_revision(pkgver)
        if name:
            names.add(name)
    return names

def list_installed() -> List[Package]:
                                                      
    if not _XBPS_QUERY:
        return []
    try:
        r = subprocess.run(
            [_XBPS_QUERY, "-l"],
            capture_output=True, text=True, timeout=30,
        )
    except Exception:
        return []

    packages = []
    for line in r.stdout.splitlines():
                                                          
        parts = line.split(None, 2)
        if len(parts) < 2:
            continue
        state = parts[0]
        pkgver = parts[1]
        summary = parts[2].strip() if len(parts) > 2 else ""
        if state.strip() != "ii":
            continue                                          
        name, version = _strip_revision(pkgver)
        if not name:
            continue
        packages.append(Package(
            id=f"xbps:{name}",
            name=name,
            summary=summary,
            version=version,
            source=PackageSource.XBPS,
            status=PackageStatus.INSTALLED,
            icon_name=_guess_icon(name),
            category=_guess_category(name, summary),
            pkgname=name,
        ))
    return packages

_AUTH_FAILURE_CODES = (126, 127)                                                     
_AUTH_TOOLS = ("pkexec", "gksu", "gksudo", "kdesudo")

def _terminate_proc(proc: subprocess.Popen):
\
\
\
                         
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
\
                                                 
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
\
\
\
       
    from .polkit_helper import build_privileged_command

    pkg_name = task.package.pkgname or task.package.name

    if task.task_type == TaskType.INSTALL:
        if not _XBPS_INSTALL:
            yield (100, "Error: xbps-install no encontrado en el sistema.")
            task.state = TaskState.FAILED
            task.error_message = "xbps-install no encontrado."
            return
        cmd = build_privileged_command(_XBPS_INSTALL, ["-y", pkg_name])
    elif task.task_type == TaskType.REMOVE:
        if not _XBPS_REMOVE:
            yield (100, "Error: xbps-remove no encontrado en el sistema.")
            task.state = TaskState.FAILED
            task.error_message = "xbps-remove no encontrado."
            return
        cmd = build_privileged_command(_XBPS_REMOVE, ["-y", pkg_name])
    else:
        return

    if task.task_type == TaskType.REMOVE:
        yield (0, tr("task_preparing_remove", name=pkg_name))
    else:
        yield (0, f"Starting {task.task_type.value}…")

    uses_auth_tool = bool(cmd) and any(
        cmd[0].endswith(tool) for tool in _AUTH_TOOLS
    )
    max_attempts = 2 if uses_auth_tool else 1

    for attempt in range(1, max_attempts + 1):
        task.log_lines.clear()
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
            task.error_message = str(e)
            return

        progress = 5
        is_remove = task.task_type == TaskType.REMOVE

        for line in _stream_output(task, proc):
            task.log_lines.append(line)

            line_lower = line.lower()
            if is_remove:
                if "removing" in line_lower:
                    progress = min(progress + 15, 70)
                    yield (progress, tr("task_removing_pkg", name=pkg_name))
                    continue
            else:
                if "downloading" in line_lower or "fetching" in line_lower:
                    progress = min(progress + 6, 60)
                elif "unpacking" in line_lower or "extracting" in line_lower:
                    progress = min(progress + 8, 85)
                elif "configuring" in line_lower:
                    progress = min(progress + 5, 95)

            yield (progress, line)

        if task.cancel_event.is_set():
            task.state = TaskState.CANCELLED
            return

        proc.wait()
        if proc.returncode == 0:
            yield (100, "Done.")
            task.state = TaskState.DONE
            return

        auth_failed = proc.returncode in _AUTH_FAILURE_CODES
        if uses_auth_tool and auth_failed and attempt < max_attempts:
            yield (0, tr("task_auth_retry"))
            continue

        tail = "\n".join(task.log_lines[-15:])
        task.state = TaskState.FAILED
        if uses_auth_tool and auth_failed:
            task.error_message = tr("task_auth_failed")
        else:
            task.error_message = tail or f"xbps finalizó con código {proc.returncode}"
        yield (100, f"Failed (exit {proc.returncode}): {task.error_message}")
        return

def refresh_repos_stream(max_retries: int = 2, retry_delay: float = 2.5,
                          is_cancelled=None):
                                                                                   
    import time as _time
    from .polkit_helper import build_privileged_command

    if not _XBPS_INSTALL:
        yield ("error", "No se encontró xbps-install en el sistema.")
        return

    cmd = build_privileged_command(_XBPS_INSTALL, ["-S"])

    attempt = 0
    while True:
        attempt += 1
        try:
            proc = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                text=True, start_new_session=True,
            )
        except Exception as exc:
            yield ("error", str(exc))
            return

        for line in iter(proc.stdout.readline, ""):
            if is_cancelled and is_cancelled():
                try:
                    proc.terminate()
                except Exception:
                    pass
                yield ("error", "Cancelado por el usuario.")
                return
            yield ("line", line.rstrip())

        proc.wait()
        if proc.returncode == 0:
            yield ("done", True)
            return
        if attempt <= max_retries:
            yield ("line", f"⚠ Fallo al sincronizar repos — reintentando ({attempt}/{max_retries})…")
            _time.sleep(retry_delay)
            continue
        yield ("error", f"xbps-install -S falló (código {proc.returncode})")
        return
