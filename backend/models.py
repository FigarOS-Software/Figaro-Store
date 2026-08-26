                                
from __future__ import annotations
import threading
from dataclasses import dataclass, field
from enum import Enum, auto
from typing import List

class PackageSource(Enum):
    FLATPAK  = "flatpak"
    XBPS     = "xbps"
    APT      = "apt"

class PackageStatus(Enum):
    NOT_INSTALLED = auto()
    INSTALLED = auto()
    UPDATE_AVAILABLE = auto()
    INSTALLING = auto()
    REMOVING = auto()
    UPDATING = auto()
    ERROR = auto()

class TaskType(Enum):
    INSTALL = "Install"
    REMOVE  = "Remove"
    REFRESH = "Refresh"

class TaskState(Enum):
    PENDING = auto()
    RUNNING = auto()
    DONE = auto()
    FAILED = auto()
    CANCELLED = auto()

@dataclass
class Package:
    id: str                                                                                           
    name: str
    summary: str
    description: str = ""
    version: str = ""
    installed_version: str = ""
    source: PackageSource = PackageSource.XBPS
    status: PackageStatus = PackageStatus.NOT_INSTALLED
    icon_name: str = "package-x-generic"
    icon_url: str = ""
    category: str = "Other"
    size_bytes: int = 0
    developer: str = ""
    website: str = ""
    license: str = ""
    tags: List[str] = field(default_factory=list)
    screenshots: List[str] = field(default_factory=list)
    rating: float = 0.0
    appstream_id: str = ""
    featured: bool = False
    top_app: bool = False
                                                                         
    pkgname: str = ""
                                                                            
    source_path: str = ""

    @property
    def size_str(self) -> str:
        if self.size_bytes <= 0:
            return "Unknown"
        if self.size_bytes < 1024:
            return f"{self.size_bytes} B"
        elif self.size_bytes < 1024 ** 2:
            return f"{self.size_bytes / 1024:.1f} KB"
        elif self.size_bytes < 1024 ** 3:
            return f"{self.size_bytes / 1024**2:.1f} MB"
        else:
            return f"{self.size_bytes / 1024**3:.2f} GB"

    @property
    def source_label(self) -> str:
        labels = {
            PackageSource.FLATPAK: "Flatpak",
            PackageSource.XBPS:    "XBPS",
            PackageSource.APT:     "APT",
        }
        return labels.get(self.source, self.source.value.upper())

    @property
    def source_short_label(self) -> str:
\
                                      
        labels = {
            PackageSource.FLATPAK: "FPK",
            PackageSource.XBPS:    "XBPS",
            PackageSource.APT:     "APT",
        }
        return labels.get(self.source, self.source.value.upper()[:3])

    @property
    def badge_css_class(self) -> str:
\
\
\
                                
        return self.source.value

    @property
    def is_installed(self) -> bool:
        return self.status in (
            PackageStatus.INSTALLED,
            PackageStatus.UPDATE_AVAILABLE,
        )

@dataclass
class Task:
    id: str
    package: Package
    task_type: TaskType
    state: TaskState = TaskState.PENDING
    progress: int = 0                 
    status_text: str = ""
    error_message: str = ""
    log_lines: List[str] = field(default_factory=list)
                                                                            
    cancel_event: threading.Event = field(
        default_factory=threading.Event, repr=False, compare=False
    )
