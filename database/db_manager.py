"""
SQLite-backed Database Manager for JARVIS

This module replaces TinyDB with a lightweight SQLite database. On first run,
if a `jarvis.json` TinyDB file exists, it will be backed up and migrated into
`data/jarvis.db` automatically.
"""

import json
import os
import sqlite3
import threading
from pathlib import Path
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional


def get_db_dir() -> Path:
    if getattr(__import__('sys'), "frozen", False):
        return Path(__import__('sys').executable).parent / "data"
    return Path(__file__).resolve().parent.parent / "data"


DB_DIR = get_db_dir()
DB_DIR.mkdir(parents=True, exist_ok=True)


class JarvisDB:
    def __init__(self, db_path: Optional[str] = None):
        self.lock = threading.RLock()
        self.db_path = Path(db_path) if db_path else DB_DIR / "jarvis.db"
        self._conn: Optional[sqlite3.Connection] = None
        self._connect()
        self._ensure_schema()
        # If legacy TinyDB json exists, attempt migration
        self._try_migrate_json(DB_DIR / "jarvis.json")

    def _connect(self):
        with self.lock:
            self._conn = sqlite3.connect(str(self.db_path), check_same_thread=False)
            self._conn.row_factory = sqlite3.Row

    def _exec(self, sql: str, params: tuple = ()):  # helper
        with self.lock:
            cur = self._conn.cursor()
            cur.execute(sql, params)
            self._conn.commit()
            return cur

    def _ensure_schema(self):
        with self.lock:
            c = self._conn.cursor()
            c.executescript(
                """
            CREATE TABLE IF NOT EXISTS conversations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT,
                user TEXT,
                ai TEXT,
                metadata TEXT
            );

            CREATE TABLE IF NOT EXISTS preferences (
                key TEXT PRIMARY KEY,
                value TEXT
            );

            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT,
                description TEXT,
                priority TEXT,
                due_date TEXT,
                created_at TEXT,
                completed INTEGER DEFAULT 0,
                recurring TEXT,
                action TEXT,
                last_triggered TEXT
            );

            CREATE TABLE IF NOT EXISTS metrics (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT,
                metric TEXT,
                value REAL,
                metadata TEXT
            );

            CREATE TABLE IF NOT EXISTS voice_commands (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT,
                command TEXT,
                action TEXT,
                success INTEGER
            );

            CREATE TABLE IF NOT EXISTS favorites (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT,
                action TEXT,
                params TEXT,
                created_at TEXT
            );

            CREATE TABLE IF NOT EXISTS reminders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                text TEXT,
                time TEXT,
                recurring TEXT,
                created_at TEXT,
                active INTEGER DEFAULT 1
            );

            CREATE TABLE IF NOT EXISTS settings (
                key TEXT PRIMARY KEY,
                value TEXT,
                updated_at TEXT
            );
            """
            )
            self._conn.commit()

    def _try_migrate_json(self, json_path: Path):
        try:
            if not json_path.exists():
                return
            # Read json
            raw = json.loads(json_path.read_text(encoding='utf-8') or '{}')
            if not isinstance(raw, dict):
                return
            # Backup
            bak = json_path.with_suffix('.json.bak')
            if not bak.exists():
                json_path.replace(bak)
            else:
                json_path.unlink()

            # Insert known sections
            convs = raw.get('conversations') or raw.get('conversations_table') or []
            for c in convs:
                self.add_conversation(c.get('user', ''), c.get('ai', ''), c.get('metadata'))

            prefs = raw.get('preferences') or []
            for p in prefs:
                k = p.get('key') if isinstance(p, dict) else None
                v = p.get('value') if isinstance(p, dict) else None
                if k:
                    self.set_preference(k, json.dumps(v) if not isinstance(v, str) else v)

            tasks = raw.get('tasks') or []
            for t in tasks:
                self.add_task(t.get('title', ''), t.get('description', ''), t.get('priority', 'normal'), t.get('due_date'))

            # basic metrics and others omitted for brevity; data is preserved in backup
        except Exception:
            # migration is best-effort; if any error, leave backup in place
            return

    def add_conversation(self, user_msg: str, ai_response: str, metadata: Dict = None) -> int:
        with self.lock:
            ts = datetime.now().isoformat()
            md = json.dumps(metadata or {})
            cur = self._exec(
                "INSERT INTO conversations (timestamp, user, ai, metadata) VALUES (?, ?, ?, ?)",
                (ts, user_msg, ai_response, md)
            )
            return cur.lastrowid

    def get_recent_conversations(self, limit: int = 50) -> List[Dict]:
        with self.lock:
            cur = self._exec("SELECT * FROM conversations ORDER BY id DESC LIMIT ?", (limit,))
            rows = cur.fetchall()
            result = []
            for row in reversed(rows):
                item = dict(row)
                metadata = item.get('metadata')
                if isinstance(metadata, str):
                    try:
                        item['metadata'] = json.loads(metadata)
                    except Exception:
                        item['metadata'] = {}
                result.append(item)
            return result

    def get_recent_voice_commands(self, limit: int = 100) -> List[Dict]:
        with self.lock:
            cur = self._exec("SELECT * FROM voice_commands ORDER BY id DESC LIMIT ?", (limit,))
            return [dict(r) for r in reversed(cur.fetchall())]

    def get_all_voice_commands(self) -> List[Dict]:
        with self.lock:
            cur = self._exec("SELECT * FROM voice_commands ORDER BY id DESC")
            return [dict(r) for r in cur.fetchall()]

    def set_preference(self, key: str, value: Any):
        with self.lock:
            val = json.dumps(value) if not isinstance(value, str) else value
            self._exec("INSERT INTO preferences(key, value) VALUES(?, ?) ON CONFLICT(key) DO UPDATE SET value=excluded.value", (key, val))

    def get_preference(self, key: str, default: Any = None) -> Any:
        with self.lock:
            cur = self._exec("SELECT value FROM preferences WHERE key = ?", (key,))
            row = cur.fetchone()
            if not row:
                return default
            val = row['value']
            try:
                return json.loads(val)
            except Exception:
                return val

    def add_task(self, title: str, description: str, priority: str = 'normal', due_date: str = None) -> int:
        with self.lock:
            ts = datetime.now().isoformat()
            cur = self._exec(
                "INSERT INTO tasks (title, description, priority, due_date, created_at, completed) VALUES (?, ?, ?, ?, ?, 0)",
                (title, description, priority, due_date, ts)
            )
            return cur.lastrowid

    def get_pending_tasks(self) -> List[Dict]:
        with self.lock:
            cur = self._exec("SELECT * FROM tasks WHERE completed = 0 ORDER BY created_at DESC")
            return [dict(r) for r in cur.fetchall()]

    def get_startup_context(self, task_limit: int = 5, conversation_limit: int = 3) -> Dict[str, Any]:
        """Return safe, compact context for a returning-user startup check-in."""
        pending = self.get_pending_tasks()[:max(0, task_limit)]
        conversations = self.get_recent_conversations(max(0, conversation_limit))
        return {
            "pending_tasks": [
                {
                    "id": task.get("id"),
                    "title": task.get("title", ""),
                    "due_date": task.get("due_date"),
                    "priority": task.get("priority", "normal"),
                }
                for task in pending
            ],
            "last_conversation_at": (
                conversations[-1].get("timestamp") if conversations else None
            ),
            "conversation_count": len(conversations),
            "has_pending_work": bool(pending),
        }

    def complete_task(self, task_id: int):
        with self.lock:
            self._exec("UPDATE tasks SET completed = 1 WHERE id = ?", (task_id,))

    def log_metric(self, metric_name: str, value: float, metadata: Dict = None):
        with self.lock:
            ts = datetime.now().isoformat()
            md = json.dumps(metadata or {})
            self._exec("INSERT INTO metrics (timestamp, metric, value, metadata) VALUES (?, ?, ?, ?)", (ts, metric_name, float(value), md))

    def get_metrics(self, metric_name: str = None, hours: int = 24) -> List[Dict]:
        with self.lock:
            cutoff = (datetime.now() - timedelta(hours=hours)).isoformat()
            if metric_name:
                cur = self._exec("SELECT * FROM metrics WHERE timestamp >= ? AND metric = ? ORDER BY timestamp DESC", (cutoff, metric_name))
            else:
                cur = self._exec("SELECT * FROM metrics WHERE timestamp >= ? ORDER BY timestamp DESC", (cutoff,))
            return [dict(r) for r in cur.fetchall()]

    def add_voice_command(self, command: str, action: str, success: bool = True):
        with self.lock:
            ts = datetime.now().isoformat()
            self._exec("INSERT INTO voice_commands (timestamp, command, action, success) VALUES (?, ?, ?, ?)", (ts, command, action, 1 if success else 0))

    def get_command_stats(self) -> Dict[str, int]:
        with self.lock:
            cur = self._exec("SELECT action, COUNT(*) as cnt FROM voice_commands GROUP BY action")
            rows = cur.fetchall()
            return {r['action']: r['cnt'] for r in rows}

    def add_favorite(self, name: str, action: str, params: Dict = None) -> int:
        with self.lock:
            ts = datetime.now().isoformat()
            p = json.dumps(params or {})
            cur = self._exec("INSERT INTO favorites (name, action, params, created_at) VALUES (?, ?, ?, ?)", (name, action, p, ts))
            return cur.lastrowid

    def get_favorites(self) -> List[Dict]:
        with self.lock:
            cur = self._exec("SELECT * FROM favorites ORDER BY id DESC")
            return [dict(r) for r in cur.fetchall()]

    def add_reminder(self, text: str, time: str, recurring: str = None) -> int:
        with self.lock:
            ts = datetime.now().isoformat()
            cur = self._exec("INSERT INTO reminders (text, time, recurring, created_at, active) VALUES (?, ?, ?, ?, 1)", (text, time, recurring, ts))
            return cur.lastrowid

    def get_active_reminders(self) -> List[Dict]:
        with self.lock:
            cur = self._exec("SELECT * FROM reminders WHERE active = 1 ORDER BY id DESC")
            return [dict(r) for r in cur.fetchall()]

    def update_setting(self, key: str, value: Any):
        with self.lock:
            ts = datetime.now().isoformat()
            val = json.dumps(value) if not isinstance(value, str) else value
            self._exec("INSERT INTO settings (key, value, updated_at) VALUES (?, ?, ?) ON CONFLICT(key) DO UPDATE SET value=excluded.value, updated_at=excluded.updated_at", (key, val, ts))

    def get_setting(self, key: str, default: Any = None) -> Any:
        with self.lock:
            cur = self._exec("SELECT value FROM settings WHERE key = ?", (key,))
            row = cur.fetchone()
            if not row:
                return default
            val = row['value']
            try:
                return json.loads(val)
            except Exception:
                return val

    def get_statistics(self) -> Dict[str, Any]:
        with self.lock:
            cur = self._exec("SELECT COUNT(*) as c FROM conversations")
            conversations = cur.fetchone()['c']
            cur = self._exec("SELECT COUNT(*) as c FROM tasks WHERE completed = 1")
            tasks_completed = cur.fetchone()['c']
            cur = self._exec("SELECT COUNT(*) as c FROM tasks WHERE completed = 0")
            tasks_pending = cur.fetchone()['c']
            cur = self._exec("SELECT COUNT(*) as c FROM voice_commands")
            commands_logged = cur.fetchone()['c']
            cur = self._exec("SELECT COUNT(*) as c FROM reminders WHERE active = 1")
            reminders_active = cur.fetchone()['c']
            cur = self._exec("SELECT COUNT(*) as c FROM favorites")
            favorites = cur.fetchone()['c']
            return {
                'conversations': conversations,
                'tasks_completed': tasks_completed,
                'tasks_pending': tasks_pending,
                'commands_logged': commands_logged,
                'reminders_active': reminders_active,
                'favorites': favorites,
            }

    def get_all_tasks(self) -> List[Dict]:
        with self.lock:
            cur = self._exec("SELECT * FROM tasks ORDER BY id DESC")
            return [dict(r) for r in cur.fetchall()]

    def update_task(self, task_id: int, updates: Dict[str, Any]):
        with self.lock:
            if not updates:
                return
            cols = []
            vals = []
            for k, v in updates.items():
                cols.append(f"{k} = ?")
                if isinstance(v, (dict, list)):
                    vals.append(json.dumps(v))
                else:
                    vals.append(v)
            vals.append(task_id)
            sql = f"UPDATE tasks SET {', '.join(cols)} WHERE id = ?"
            self._exec(sql, tuple(vals))

    def export_data(self, filepath: str):
        with self.lock:
            out = {}
            for tbl in ['conversations','preferences','tasks','metrics','voice_commands','favorites','reminders','settings']:
                cur = self._exec(f"SELECT * FROM {tbl}")
                rows = [dict(r) for r in cur.fetchall()]
                out[tbl] = rows
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(out, f, indent=2, default=str)

    def backup_database(self, filepath: str):
        with self.lock:
            backup_conn = sqlite3.connect(str(filepath))
            try:
                self._conn.backup(backup_conn)
            finally:
                backup_conn.close()

    def close(self):
        with self.lock:
            try:
                if self._conn:
                    self._conn.commit()
                    self._conn.close()
            except Exception:
                pass


# Global database instance
_db_instance: Optional[JarvisDB] = None


def get_db() -> JarvisDB:
    global _db_instance
    if _db_instance is None:
        _db_instance = JarvisDB()
    return _db_instance
