import json
from pathlib import Path
import sys
from threading import Lock
from tinydb import TinyDB, Query

def get_base_dir() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).parent
    return Path(__file__).resolve().parent.parent

BASE_DIR = get_base_dir()
DB_PATH  = BASE_DIR / "memory" / "long_term_db.json"
_lock    = Lock()
_db      = None

def get_db() -> TinyDB:
    global _db
    if _db is None:
        DB_PATH.parent.mkdir(parents=True, exist_ok=True)
        _db = TinyDB(str(DB_PATH))
    return _db

def insert_document(collection: str, document: dict) -> int:
    with _lock:
        db = get_db()
        table = db.table(collection)
        return table.insert(document)

def get_all_documents(collection: str) -> list[dict]:
    with _lock:
        db = get_db()
        table = db.table(collection)
        return table.all()

def search_documents(collection: str, key: str, value: str) -> list[dict]:
    with _lock:
        db = get_db()
        table = db.table(collection)
        q = Query()
        return table.search(q[key] == value)

def update_document(collection: str, key: str, value: str, updates: dict) -> list[int]:
    with _lock:
        db = get_db()
        table = db.table(collection)
        q = Query()
        return table.update(updates, q[key] == value)

def delete_document(collection: str, key: str, value: str) -> list[int]:
    with _lock:
        db = get_db()
        table = db.table(collection)
        q = Query()
        return table.remove(q[key] == value)
