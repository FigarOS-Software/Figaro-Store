                                               
from __future__ import annotations

import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Gtk, Adw

from core.i18n import tr
from backend.models import Task, TaskState, TaskType
from backend.task_manager import TaskManager

_TYPE_ICON = {
    TaskType.INSTALL: "document-save-symbolic",
    TaskType.REMOVE:  "user-trash-symbolic",
    TaskType.REFRESH: "view-refresh-symbolic",
}

_STATE_CSS = {
    TaskState.PENDING:   "dim-label",
    TaskState.RUNNING:   "accent",
    TaskState.DONE:      "success",
    TaskState.FAILED:    "error",
    TaskState.CANCELLED: "warning",
}

class TaskRow(Adw.ActionRow):
\
\
                                                                      
    __gtype_name__ = "TaskRow"

    def __init__(self, task: Task, on_cancel):
        super().__init__()
        self.task_id = task.id
        self._on_cancel = on_cancel
        self._state_css = ""

        self.set_title(task.package.name)
        self.add_prefix(Gtk.Image.new_from_icon_name(
            _TYPE_ICON.get(task.task_type, "package-x-generic-symbolic")
        ))

        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        box.set_valign(Gtk.Align.CENTER)
        box.set_margin_top(4)
        box.set_margin_bottom(4)

        self._status_lbl = Gtk.Label(label="")
        self._status_lbl.set_xalign(0)
        self._status_lbl.add_css_class("caption")
        box.append(self._status_lbl)

        self._progress = Gtk.ProgressBar()
        self._progress.set_show_text(False)
        box.append(self._progress)

        self.add_suffix(box)

        self._state_lbl = Gtk.Label(label="")
        self._state_lbl.add_css_class("caption-heading")
        self.add_suffix(self._state_lbl)

        self._cancel_btn = Gtk.Button()
        self._cancel_btn.set_icon_name("process-stop-symbolic")
        self._cancel_btn.set_valign(Gtk.Align.CENTER)
        self._cancel_btn.add_css_class("flat")
        self._cancel_btn.set_tooltip_text(tr("task_cancel_tooltip"))
        self._cancel_btn.connect("clicked", lambda _b: self._on_cancel(self.task_id))
        self.add_suffix(self._cancel_btn)

        self._set_state_style(task.state)

    def update_progress(self, progress: int, status: str):
        self._progress.set_fraction(max(0.0, min(1.0, progress / 100)))
        trimmed = status[:80] + "…" if len(status) > 80 else status
        self._status_lbl.set_label(trimmed)
        self._status_lbl.set_tooltip_text(status)
        self._set_state_style(TaskState.RUNNING)

    def set_done(self, success: bool, message: str):
        self._progress.set_fraction(1.0)
        state = TaskState.DONE if success else TaskState.FAILED
        self._set_state_style(state)
        self._cancel_btn.set_visible(False)
        self._progress.set_visible(False)
        if success:
            self._status_lbl.set_label(tr("task_completed_success"))
            self._status_lbl.set_tooltip_text("")
        else:
            self._status_lbl.set_label(tr("task_completed_error", error=message[:60]))
            self._status_lbl.set_tooltip_text(message)

    def set_cancelled(self):
\
\
                                                                
        self._set_state_style(TaskState.CANCELLED)
        self._cancel_btn.set_visible(False)
        self._progress.set_visible(False)
        self._status_lbl.set_label(tr("task_cancelled"))
        self._status_lbl.set_tooltip_text("")

    def _set_state_style(self, state: TaskState):
        labels = {
            TaskState.PENDING:   tr("task_pending"),
            TaskState.RUNNING:   tr("task_running"),
            TaskState.DONE:      tr("task_done"),
            TaskState.FAILED:    tr("task_failed"),
            TaskState.CANCELLED: tr("task_cancelled"),
        }
        self._state_lbl.set_label(labels.get(state, state.name))
        if self._state_css:
            self._state_lbl.remove_css_class(self._state_css)
        self._state_css = _STATE_CSS.get(state, "dim-label")
        self._state_lbl.add_css_class(self._state_css)

class TasksPage(Gtk.Box):
\
                                                                      
    __gtype_name__ = "TasksPage"

    def __init__(self, task_manager: TaskManager):
        super().__init__(orientation=Gtk.Orientation.VERTICAL)
        self._tm = task_manager
        self._rows: dict[str, TaskRow] = {}

        scroller = Gtk.ScrolledWindow()
        scroller.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        scroller.set_vexpand(True)
        self.append(scroller)

        clamp = Adw.Clamp()
        clamp.set_maximum_size(900)
        clamp.set_margin_top(16)
        clamp.set_margin_bottom(24)
        clamp.set_margin_start(16)
        clamp.set_margin_end(16)
        scroller.set_child(clamp)

        content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        clamp.set_child(content)

        header_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        title = Gtk.Label(label=tr("nav_tasks"))
        title.set_xalign(0)
        title.add_css_class("title-3")
        title.set_hexpand(True)
        header_row.append(title)

        self._clear_btn = Gtk.Button(label=tr("tasks_clear_finished"))
        self._clear_btn.connect("clicked", self._clear_finished)
        header_row.append(self._clear_btn)
        content.append(header_row)

        self._status_lbl = Gtk.Label(label=tr("tasks_no_active"))
        self._status_lbl.set_xalign(0)
        self._status_lbl.add_css_class("dim-label")
        content.append(self._status_lbl)

        self._list_box = Gtk.ListBox()
        self._list_box.add_css_class("boxed-list")
        self._list_box.set_selection_mode(Gtk.SelectionMode.NONE)
        content.append(self._list_box)

        self._empty_status = Adw.StatusPage()
        self._empty_status.set_icon_name("view-list-ordered-symbolic")
        self._empty_status.set_title(tr("tasks_no_active"))
        content.append(self._empty_status)

        task_manager.connect("task-added", self._on_task_added)
        task_manager.connect("task-updated", self._on_task_updated)
        task_manager.connect("task-completed", self._on_task_completed)

        for task in self._tm.all_tasks:
            self._on_task_added(None, task)
            if task.state in (TaskState.DONE, TaskState.FAILED, TaskState.CANCELLED):
                self._on_task_completed(None, task.id, task.state == TaskState.DONE, task.error_message or "")
            elif task.state == TaskState.RUNNING:
                self._on_task_updated(None, task.id, task.progress, task.status_text)
        self._refresh_status()

    def _on_task_added(self, sender, task: Task):
        row = TaskRow(task, on_cancel=self._tm.cancel)
        self._rows[task.id] = row
        self._list_box.append(row)
        self._refresh_status()

    def _on_task_updated(self, sender, task_id: str, progress: int, status: str):
        row = self._rows.get(task_id)
        if row:
            row.update_progress(progress, status)

    def _on_task_completed(self, sender, task_id: str, success: bool, message: str):
        row = self._rows.get(task_id)
        task = self._tm.get_task(task_id)
        if row is not None:
            if task is not None and task.state == TaskState.CANCELLED:
                row.set_cancelled()
            else:
                row.set_done(success, message)
        self._refresh_status()

    def _refresh_status(self):
        active = len(self._tm.active_tasks)
        total = len(self._tm.all_tasks)
        has_rows = total > 0
        self._list_box.set_visible(has_rows)
        self._empty_status.set_visible(not has_rows)

        if active > 0:
            self._status_lbl.set_label(tr("tasks_active_summary", active=active, total=total))
        elif total > 0:
            self._status_lbl.set_label(tr("tasks_no_active_with_finished", total=total))
        else:
            self._status_lbl.set_label(tr("tasks_no_active"))

    def refresh(self):
\
\
                                                                           
        self._refresh_status()

    def _clear_finished(self, _btn):
        done_states = {TaskState.DONE, TaskState.FAILED, TaskState.CANCELLED}
        to_remove = [
            tid for tid, row in self._rows.items()
            if (t := self._tm.get_task(tid)) is not None and t.state in done_states
        ]
        for tid in to_remove:
            row = self._rows.pop(tid)
            self._list_box.remove(row)
        self._refresh_status()
