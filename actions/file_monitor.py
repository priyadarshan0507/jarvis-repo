"""Lightweight, opt-in monitoring for user-configured folders.

The monitor records file changes for assistant workflows; it does not read file
contents, upload data, or monitor operating-system directories by default.
"""

from __future__ import annotations

import json
import os
import threading
import time
from pathlib import Path
from typing import Callable, Iterable


DEFAULT_IGNORED_DIRS = {
    ".git", ".venv", "venv", "node_modules", "__pycache__",
    "AppData", "Program Files", "Program Files (x86)", "Windows",
}


class FileMonitor:
    def __init__(
        self,
        roots: Iterable[str] | None = None,
        on_change: Callable[[str, str], None] | None = None,
        interval: float = 3.0,
    ):
        default_root = Path.home() / "Documents"
        configured = [Path(p).expanduser() for p in (roots or [str(default_root)])]
        self.roots = [p for p in configured if p.exists() and p.is_dir()]
        self.on_change = on_change
        self.interval = max(1.0, interval)
        self._ignored = set(DEFAULT_IGNORED_DIRS)
        self._snapshot: dict[str, tuple[int, int]] = {}
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None

    def _iter_files(self):
        for root in self.roots:
            for current, dirs, files in os.walk(root):
                dirs[:] = [d for d in dirs if d not in self._ignored and not d.startswith(".")]
                for name in files:
                    path = Path(current) / name
                    try:
                        stat = path.stat()
                    except OSError:
                        continue
                    yield str(path), (stat.st_mtime_ns, stat.st_size)

    def scan(self) -> list[tuple[str, str]]:
        current = dict(self._iter_files())
        changes: list[tuple[str, str]] = []
        for path in current.keys() - self._snapshot.keys():
            changes.append(("created", path))
        for path in self._snapshot.keys() - current.keys():
            changes.append(("deleted", path))
        for path in current.keys() & self._snapshot.keys():
            if current[path] != self._snapshot[path]:
                changes.append(("modified", path))
        self._snapshot = current
        return sorted(changes)

    def _run(self):
        self.scan()
        while not self._stop.wait(self.interval):
            for kind, path in self.scan():
                if self.on_change:
                    self.on_change(kind, path)

    def start(self) -> bool:
        if self._thread and self._thread.is_alive():
            return False
        self._stop.clear()
        self._thread = threading.Thread(target=self._run, name="jarvis-file-monitor", daemon=True)
        self._thread.start()
        return True

    def stop(self) -> bool:
        was_running = bool(self._thread and self._thread.is_alive())
        self._stop.set()
        if self._thread and self._thread is not threading.current_thread():
            self._thread.join(timeout=2)
        self._thread = None
        return was_running

    @property
    def running(self) -> bool:
        return bool(self._thread and self._thread.is_alive())


def load_monitor_roots(config_path: str | os.PathLike[str]) -> list[str]:
    try:
        data = json.loads(Path(config_path).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return [str(Path.home() / "Documents")]
    roots = data.get("monitor_roots", []) if isinstance(data, dict) else []
    if not isinstance(roots, list):
        return [str(Path.home() / "Documents")]
    return [str(root) for root in roots if isinstance(root, str) and root.strip()]
