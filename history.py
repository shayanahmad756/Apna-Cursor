"""The list of saved chats. The messages themselves are kept by LangGraph."""
import sqlite3
from contextlib import closing

import agent as brain


def query(sql: str, *values):
    with closing(sqlite3.connect(brain.DB)) as db, db:
        db.execute("CREATE TABLE IF NOT EXISTS chats (id TEXT PRIMARY KEY, root TEXT, title TEXT)")
        return db.execute(sql, values).fetchall()


def remember(chat_id: str, first_message: str):
    query("INSERT OR IGNORE INTO chats VALUES (?, ?, ?)",
          chat_id, str(brain.ROOT), first_message[:40])


def all_chats():
    """(id, title) pairs for this project, newest first."""
    return query("SELECT id, title FROM chats WHERE root = ? ORDER BY rowid DESC", str(brain.ROOT))


def delete(chat_id: str):
    query("DELETE FROM chats WHERE id = ?", chat_id)
    brain.memory.delete_thread(chat_id)