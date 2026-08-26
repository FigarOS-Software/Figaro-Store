                                            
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

_APT_CACHE   = shutil.which("apt-cache")
_APT_GET     = shutil.which("apt-get")
_DPKG_QUERY  = shutil.which("dpkg-query")

def apt_available() -> bool:
    return bool(_APT_CACHE and _DPKG_QUERY)

_ICON_MAP: dict[str, str] = {
    "firefox":      "firefox",
    "chromium":     "chromium",
    "vlc":          "vlc",
    "gimp":         "gimp",
    "inkscape":     "inkscape",
    "libreoffice":  "libreoffice-writer",
    "code":         "com.visualstudio.code",
    "vim":          "vim",
    "neovim":       "nvim",
    "git":          "git",
    "python3":      "python3",
    "nodejs":       "nodejs",
    "obs-studio":   "com.obsproject.Studio",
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
    ("neovim", "Development"), ("code", "Development"), ("rust", "Development"),
    ("cargo", "Development"), ("golang", "Development"), ("jdk", "Development"),
    ("htop", "Utilities"), ("archive", "Utilities"), ("zip", "Utilities"),
    ("xfce4", "System"), ("lxqt", "System"), ("mate", "System"),
    ("cinnamon", "System"), ("systemd", "System"), ("linux-image", "System"),
    ("libreoffice", "Office"), ("office", "Office"),
]

def _guess_category(pkgname: str, short_desc: str) -> str:
    haystack = f"{pkgname} {short_desc}".lower()
    for keyword, category in _KEYWORD_CATEGORY_MAP:
                                                                        
        if re.search(r"\b{}\b".format(re.escape(keyword)), haystack):
            return category
    return "Other"

def _installed_versions() -> dict[str, str]:
                                                                                   
    if not _DPKG_QUERY:
        return {}
    try:
        r = subprocess.run(
            [_DPKG_QUERY, "-W", "-f=${db:Status-Abbrev}\t${Package}\t${Version}\n"],
            capture_output=True, text=True, timeout=20,
        )
    except Exception:
        return {}
    result: dict[str, str] = {}
    for line in r.stdout.splitlines():
        parts = line.split("\t")
        if len(parts) != 3:
            continue
        status_abbrev, name, version = parts
        if status_abbrev.strip() == "ii":
            result[name] = version
    return result

def _show_fields(pkg_name: str) -> Optional[dict]:
                                                                          
    if not _APT_CACHE:
        return None
    try:
        r = subprocess.run(
            [_APT_CACHE, "show", pkg_name],
            capture_output=True, text=True, timeout=10,
        )
    except Exception:
        return None
    if r.returncode != 0 or not r.stdout.strip():
        return None

    fields: dict[str, str] = {}
    current_key = None
    for line in r.stdout.splitlines():
        if not line.strip():
            break                         
        if line.startswith(" ") and current_key:
            fields[current_key] += "\n" + line.strip()
            continue
        if ":" in line:
            key, _, value = line.partition(":")
            current_key = key.strip()
            fields[current_key] = value.strip()
    return fields or None

def _package_from_fields(pkg_name: str, fields: dict, installed_versions: dict[str, str]) -> Package:
    version = fields.get("Version", "")
    summary = fields.get("Description", fields.get("Description-en", "")).split("\n")[0]
    try:
        size_bytes = int(fields.get("Installed-Size", "0")) * 1024
    except ValueError:
        size_bytes = 0
    status = PackageStatus.INSTALLED if pkg_name in installed_versions else PackageStatus.NOT_INSTALLED
    return Package(
        id=f"apt:{pkg_name}",
        name=pkg_name,
        summary=summary,
        description=summary,
        version=installed_versions.get(pkg_name, version),
        source=PackageSource.APT,
        status=status,
        icon_name=_guess_icon(pkg_name),
        category=_guess_category(pkg_name, summary),
        size_bytes=size_bytes,
        developer=fields.get("Maintainer", ""),
        website=fields.get("Homepage", ""),
        license=fields.get("License", ""),
        pkgname=pkg_name,
    )

def search(query: str, limit: int = 200) -> List[Package]:
                                                                    
    if not _APT_CACHE:
        return []
    try:
        result = subprocess.run(
            [_APT_CACHE, "search", "--names-only", query],
            capture_output=True, text=True, timeout=15,
        )
    except (subprocess.TimeoutExpired, FileNotFoundError):
        return []

    installed_versions = _installed_versions()
    packages: List[Package] = []
                                                     
    for line in result.stdout.strip().splitlines()[:limit]:
        line = line.strip()
        if not line or " - " not in line:
            continue
        name, _, summary = line.partition(" - ")
        name = name.strip()
        summary = summary.strip()
        if not name:
            continue
        status = (
            PackageStatus.INSTALLED if name in installed_versions
            else PackageStatus.NOT_INSTALLED
        )
        packages.append(Package(
            id=f"apt:{name}",
            name=name,
            summary=summary,
            description=summary,
            version=installed_versions.get(name, ""),
            source=PackageSource.APT,
            status=status,
            icon_name=_guess_icon(name),
            category=_guess_category(name, summary),
            pkgname=name,
        ))
    return packages

def get_details(pkg_name: str) -> Optional[Package]:
                                                                         
    fields = _show_fields(pkg_name)
    if not fields:
        return None
    installed_versions = _installed_versions()
    return _package_from_fields(pkg_name, fields, installed_versions)

def list_installed() -> List[Package]:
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
       
    if not _DPKG_QUERY:
        return []
    try:
        r = subprocess.run(
            [_DPKG_QUERY, "-W",
             "-f=${db:Status-Abbrev}\t${Package}\t${Version}\t${binary:Summary}\n"],
            capture_output=True, text=True, timeout=20,
        )
    except Exception:
        return []

    packages = []
    for line in r.stdout.splitlines():
        parts = line.split("\t", 3)
        if len(parts) < 3:
            continue
        status_abbrev = parts[0].strip()
        name = parts[1].strip()
        version = parts[2].strip()
        summary = parts[3].strip() if len(parts) > 3 else ""
        if status_abbrev != "ii" or not name:
            continue
        packages.append(Package(
            id=f"apt:{name}",
            name=name,
            summary=summary,
            version=version,
            source=PackageSource.APT,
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
\
\
\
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
\
       
    from .polkit_helper import build_privileged_command

    pkg_name = task.package.pkgname or task.package.name
    env = dict(os.environ, DEBIAN_FRONTEND="noninteractive")

    if task.task_type == TaskType.INSTALL:
        if not _APT_GET:
            yield (100, "Error: apt-get no encontrado en el sistema.")
            task.state = TaskState.FAILED
            task.error_message = "apt-get no encontrado."
            return
        cmd = build_privileged_command(_APT_GET, ["install", "-y", pkg_name])
    elif task.task_type == TaskType.REMOVE:
        if not _APT_GET:
            yield (100, "Error: apt-get no encontrado en el sistema.")
            task.state = TaskState.FAILED
            task.error_message = "apt-get no encontrado."
            return
        cmd = build_privileged_command(_APT_GET, ["remove", "-y", pkg_name])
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
                env=env,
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
                if "get:" in line_lower or "downloading" in line_lower:
                    progress = min(progress + 6, 60)
                elif "unpacking" in line_lower:
                    progress = min(progress + 8, 85)
                elif "setting up" in line_lower:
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
            task.error_message = tail or f"apt-get finalizó con código {proc.returncode}"
        yield (100, f"Failed (exit {proc.returncode}): {task.error_message}")
        return

def refresh_repos_stream(max_retries: int = 2, retry_delay: float = 2.5,
                          is_cancelled=None):
                                                                
    import time as _time
    from .polkit_helper import build_privileged_command

    if not _APT_GET:
        yield ("error", "No se encontró apt-get en el sistema.")
        return

    cmd = build_privileged_command(_APT_GET, ["update"])
    env = dict(os.environ, DEBIAN_FRONTEND="noninteractive")

    attempt = 0
    while True:
        attempt += 1
        try:
            proc = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                text=True, start_new_session=True, env=env,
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
        yield ("error", f"apt-get update falló (código {proc.returncode})")
        return
