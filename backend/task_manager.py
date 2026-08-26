                                                           
from __future__ import annotations

import threading
import uuid
from typing import Optional

import gi
gi.require_version("GLib", "2.0")
from gi.repository import GLib, GObject

from .models import Package, Task, TaskType, TaskState, PackageSource
                                                                   
class TaskWorker(threading.Thread):
\
\
\
\
\
       
    def __init__(self, task: Task, on_progress, on_finished):
        super().__init__(daemon=True)
        self.task = task
        self._on_progress = on_progress
        self._on_finished = on_finished

    def cancel(self):
                                                                       
        self.task.cancel_event.set()

    def run(self):
        from . import flatpak_backend
        from . import xbps_backend
        from . import apt_backend

        task = self.task
        task.state = TaskState.RUNNING

        if task.package.source == PackageSource.FLATPAK:
            backend = flatpak_backend
        elif task.package.source == PackageSource.APT:
            backend = apt_backend
        else:
            backend = xbps_backend

        try:
            for progress, status in backend.run_task(task):
                if task.cancel_event.is_set():
                    task.state = TaskState.CANCELLED
                    break
                task.progress = progress
                task.status_text = status
                GLib.idle_add(self._on_progress, task.id, progress, status)
        except Exception as e:
            task.state = TaskState.FAILED
            task.error_message = str(e)
            GLib.idle_add(self._on_finished, task.id, False, str(e))
            return

        if task.state == TaskState.CANCELLED:
            GLib.idle_add(self._on_finished, task.id, False, "")
        else:
            success = task.state == TaskState.DONE
            GLib.idle_add(
                self._on_finished,
                task.id,
                success,
                "Done" if success else task.error_message,
            )

class TaskManager(GObject.Object):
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
\
\
\
\
\
\
       
    __gsignals__ = {
        "task-added":     (GObject.SignalFlags.RUN_FIRST, None, (object,)),         
        "task-updated":   (GObject.SignalFlags.RUN_FIRST, None, (str, int, str)),                        
        "task-completed": (GObject.SignalFlags.RUN_FIRST, None, (str, bool, str)),                       
    }

    _MAX_CONCURRENT_BY_SOURCE = {
        PackageSource.XBPS:    1,                                      
        PackageSource.APT:     1,                                                 
        PackageSource.FLATPAK: 3,                                         
    }
    _DEFAULT_MAX_CONCURRENT = 1

    def __init__(self):
        super().__init__()
        self._tasks:   dict[str, Task]       = {}
        self._workers: dict[str, TaskWorker] = {}
        self._queue:   list[str]             = []

    def submit(self, package: Package, task_type: TaskType) -> Task:
\
\
\
\
\
\
           
        task = Task(
            id=str(uuid.uuid4()),
            package=package,
            task_type=task_type,
        )
        self._tasks[task.id] = task
        self._queue.append(task.id)
        self.emit("task-added", task)
        self._try_start_next()
        return task

    def cancel(self, task_id: str):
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
\
\
\
\
\
\
\
\
\
           
        task = self._tasks.get(task_id)
        if task is None:
            return

        worker = self._workers.get(task_id)
        if worker is not None and worker.is_alive():
                                                                       
            task.cancel_event.set()
            return

        if task.state == TaskState.PENDING:
                                                                            
            task.state = TaskState.CANCELLED
            if task_id in self._queue:
                self._queue.remove(task_id)
            self._workers.pop(task_id, None)
            self.emit("task-completed", task_id, False, "")
            self._try_start_next()
                                                                          
    @property
    def active_tasks(self) -> list[Task]:
        return [t for t in self._tasks.values()
                if t.state in (TaskState.RUNNING, TaskState.PENDING)]

    @property
    def all_tasks(self) -> list[Task]:
        return list(self._tasks.values())

    def get_task(self, task_id: str) -> Optional[Task]:
                                                                                  
        return self._tasks.get(task_id)

    def _running_count_by_source(self) -> dict[PackageSource, int]:
        counts: dict[PackageSource, int] = {}
        for task_id, worker in self._workers.items():
            if not worker.is_alive():
                continue
            task = self._tasks.get(task_id)
            if task is None:
                continue
            src = task.package.source
            counts[src] = counts.get(src, 0) + 1
        return counts

    def _try_start_next(self):
\
\
\
                                                                  
        running = self._running_count_by_source()
        still_pending: list[str] = []

        for task_id in self._queue:
            task = self._tasks.get(task_id)
            if task is None or task.state != TaskState.PENDING:
                continue

            src = task.package.source
            limit = self._MAX_CONCURRENT_BY_SOURCE.get(src, self._DEFAULT_MAX_CONCURRENT)
            if running.get(src, 0) >= limit:
                still_pending.append(task_id)
                continue

            self._start_task(task)
            running[src] = running.get(src, 0) + 1

        self._queue = still_pending

    def _start_task(self, task: Task):
        worker = TaskWorker(task, on_progress=self._on_progress, on_finished=self._on_finished)
        self._workers[task.id] = worker
        worker.start()

    def _on_progress(self, task_id: str, progress: int, status: str) -> bool:
        self.emit("task-updated", task_id, progress, status)
        return GLib.SOURCE_REMOVE

    def _on_finished(self, task_id: str, success: bool, message: str) -> bool:
        self._workers.pop(task_id, None)
        self.emit("task-completed", task_id, success, message)

        task = self._tasks.get(task_id)
        if task and task.state != TaskState.CANCELLED:
            try:
                from .notifier import notify_task_done
                notify_task_done(task.package.name, task.task_type.value, success)
            except Exception:
                pass

        self._try_start_next()
        return GLib.SOURCE_REMOVE
