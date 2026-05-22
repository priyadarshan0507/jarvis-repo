"""
Database Manager for JARVIS — Persistent Storage & Analytics

Provides TinyDB-based persistence for:
- Conversation history
- User preferences
- Task scheduling
- Performance metrics
- Voice command logs
- File metadata
"""

import json
import os
import threading
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, List, Optional
from tinydb import TinyDB, Query

class ThreadSafeTableProxy:
    def __init__(self, table, lock):
        self._table = table
        self._lock = lock

    def __getattr__(self, name):
        attr = getattr(self._table, name)
        if callable(attr):
            def locked_method(*args, **kwargs):
                with self._lock:
                    return attr(*args, **kwargs)
            return locked_method
        return attr

    def __len__(self):
        with self._lock:
            return len(self._table)

    def __iter__(self):
        with self._lock:
            return iter(list(self._table))

    def __getitem__(self, item):
        with self._lock:
            return self._table[item]

    def __setitem__(self, key, value):
        with self._lock:
            self._table[key] = value

    def __delitem__(self, key):
        with self._lock:
            del self._table[key]

class ThreadSafeTinyDBProxy:
    def __init__(self, db, lock):
        self._db = db
        self._lock = lock

    def __getattr__(self, name):
        attr = getattr(self._db, name)
        if callable(attr):
            def locked_method(*args, **kwargs):
                with self._lock:
                    result = attr(*args, **kwargs)
                    if hasattr(result, 'insert') or hasattr(result, 'search'):
                        return ThreadSafeTableProxy(result, self._lock)
                    return result
            return locked_method
        return attr

    def table(self, name, **kwargs):
        with self._lock:
            tbl = self._db.table(name, **kwargs)
            return ThreadSafeTableProxy(tbl, self._lock)

def get_db_dir() -> Path:
    if getattr(__import__('sys'), "frozen", False):
        return Path(__import__('sys').executable).parent / "data"
    return Path(__file__).resolve().parent.parent / "data"

DB_DIR = get_db_dir()
DB_DIR.mkdir(parents=True, exist_ok=True)

class JarvisDB:
    """Central database manager for JARVIS"""
    
    def __init__(self):
        self.lock = threading.RLock()
        self.db_path = DB_DIR / "jarvis.json"
        with self.lock:
            self._ensure_db_file()
            self._raw_db = TinyDB(str(self.db_path))
            self.db = ThreadSafeTinyDBProxy(self._raw_db, self.lock)
            
            # Initialize tables
            self._ensure_tables()

    def _ensure_db_file(self):
        with self.lock:
            if self.db_path.exists():
                try:
                    content = self.db_path.read_text(encoding="utf-8").strip()
                    if not content:
                        self.db_path.write_text("{}", encoding="utf-8")
                    else:
                        json.loads(content)
                except (json.JSONDecodeError, OSError):
                    self.db_path.write_text("{}", encoding="utf-8")
            else:
                self.db_path.write_text("{}", encoding="utf-8")
    
    def _ensure_tables(self):
        """Ensure all required tables exist"""
        with self.lock:
            tables_needed = [
                'conversations',
                'preferences',
                'tasks',
                'metrics',
                'voice_commands',
                'file_metadata',
                'favorites',
                'reminders',
                'settings',
            ]
            for table_name in tables_needed:
                if table_name not in self.db.tables():
                    self.db.table(table_name)
    
    def add_conversation(self, user_msg: str, ai_response: str, metadata: Dict = None) -> int:
        """Log a conversation exchange"""
        with self.lock:
            table = self.db.table('conversations')
            doc = {
                'timestamp': datetime.now().isoformat(),
                'user': user_msg,
                'ai': ai_response,
                'metadata': metadata or {},
            }
            return table.insert(doc)
    
    def get_recent_conversations(self, limit: int = 50) -> List[Dict]:
        """Retrieve recent conversation history"""
        with self.lock:
            table = self.db.table('conversations')
            all_convs = table.all()
            return all_convs[-limit:]
    
    def set_preference(self, key: str, value: Any):
        """Set user preference"""
        with self.lock:
            table = self.db.table('preferences')
            Query = __import__('tinydb').Query
            q = Query()
            table.upsert({'key': key, 'value': value}, q.key == key)
    
    def get_preference(self, key: str, default: Any = None) -> Any:
        """Get user preference"""
        with self.lock:
            table = self.db.table('preferences')
            Query = __import__('tinydb').Query
            q = Query()
            result = table.search(q.key == key)
            return result[0]['value'] if result else default
    
    def add_task(self, title: str, description: str, priority: str = 'normal', due_date: str = None) -> int:
        """Add scheduled task"""
        with self.lock:
            table = self.db.table('tasks')
            doc = {
                'title': title,
                'description': description,
                'priority': priority,
                'due_date': due_date,
                'created_at': datetime.now().isoformat(),
                'completed': False,
            }
            return table.insert(doc)
    
    def get_pending_tasks(self) -> List[Dict]:
        """Get incomplete tasks"""
        with self.lock:
            table = self.db.table('tasks')
            Query = __import__('tinydb').Query
            q = Query()
            return table.search(q.completed == False)
    
    def complete_task(self, task_id: int):
        """Mark task as completed"""
        with self.lock:
            table = self.db.table('tasks')
            table.update({'completed': True}, doc_ids=[task_id])
    
    def log_metric(self, metric_name: str, value: float, metadata: Dict = None):
        """Log performance metric"""
        with self.lock:
            table = self.db.table('metrics')
            doc = {
                'timestamp': datetime.now().isoformat(),
                'metric': metric_name,
                'value': value,
                'metadata': metadata or {},
            }
            table.insert(doc)
    
    def get_metrics(self, metric_name: str = None, hours: int = 24) -> List[Dict]:
        """Retrieve metrics from last N hours"""
        with self.lock:
            table = self.db.table('metrics')
            Query = __import__('tinydb').Query
            q = Query()
            
            cutoff_time = (datetime.now() - __import__('datetime').timedelta(hours=hours)).isoformat()
            results = table.search(q.timestamp >= cutoff_time)
            
            if metric_name:
                results = [r for r in results if r.get('metric') == metric_name]
            
            return results
    
    def add_voice_command(self, command: str, action: str, success: bool = True):
        """Log voice command usage"""
        with self.lock:
            table = self.db.table('voice_commands')
            doc = {
                'timestamp': datetime.now().isoformat(),
                'command': command,
                'action': action,
                'success': success,
            }
            table.insert(doc)
    
    def get_command_stats(self) -> Dict[str, int]:
        """Get voice command statistics"""
        with self.lock:
            table = self.db.table('voice_commands')
            commands = table.all()
            stats = {}
            for cmd in commands:
                action = cmd.get('action', 'unknown')
                stats[action] = stats.get(action, 0) + 1
            return stats
    
    def add_favorite(self, name: str, action: str, params: Dict = None) -> int:
        """Add quick access favorite"""
        with self.lock:
            table = self.db.table('favorites')
            doc = {
                'name': name,
                'action': action,
                'params': params or {},
                'created_at': datetime.now().isoformat(),
            }
            return table.insert(doc)
    
    def get_favorites(self) -> List[Dict]:
        """Get all favorites"""
        with self.lock:
            table = self.db.table('favorites')
            return table.all()
    
    def add_reminder(self, text: str, time: str, recurring: str = None) -> int:
        """Add smart reminder"""
        with self.lock:
            table = self.db.table('reminders')
            doc = {
                'text': text,
                'time': time,
                'recurring': recurring,
                'created_at': datetime.now().isoformat(),
                'active': True,
            }
            return table.insert(doc)
    
    def get_active_reminders(self) -> List[Dict]:
        """Get active reminders"""
        with self.lock:
            table = self.db.table('reminders')
            Query = __import__('tinydb').Query
            q = Query()
            return table.search(q.active == True)
    
    def update_setting(self, key: str, value: Any):
        """Update system setting"""
        with self.lock:
            table = self.db.table('settings')
            Query = __import__('tinydb').Query
            q = Query()
            table.upsert({'key': key, 'value': value, 'updated_at': datetime.now().isoformat()}, q.key == key)
    
    def get_setting(self, key: str, default: Any = None) -> Any:
        """Get system setting"""
        with self.lock:
            table = self.db.table('settings')
            Query = __import__('tinydb').Query
            q = Query()
            result = table.search(q.key == key)
            return result[0]['value'] if result else default
    
    def get_statistics(self) -> Dict[str, Any]:
        """Get overall statistics"""
        with self.lock:
            return {
                'conversations': len(self.db.table('conversations')),
                'tasks_completed': len([t for t in self.db.table('tasks').all() if t.get('completed')]),
                'tasks_pending': len([t for t in self.db.table('tasks').all() if not t.get('completed')]),
                'commands_logged': len(self.db.table('voice_commands')),
                'reminders_active': len([r for r in self.db.table('reminders').all() if r.get('active')]),
                'favorites': len(self.db.table('favorites')),
            }
    
    def export_data(self, filepath: str):
        """Export all data to JSON file"""
        with self.lock:
            all_data = {}
            for table_name in self.db.tables():
                all_data[table_name] = self.db.table(table_name).all()
            
            with open(filepath, 'w') as f:
                json.dump(all_data, f, indent=2, default=str)
    
    def close(self):
        """Close database connection"""
        with self.lock:
            self.db.close()


# Global database instance
_db_instance: Optional[JarvisDB] = None

def get_db() -> JarvisDB:
    """Get or create database instance"""
    global _db_instance
    if _db_instance is None:
        _db_instance = JarvisDB()
    return _db_instance
