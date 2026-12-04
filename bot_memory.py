import sqlite3
import time

DB_PATH = "bot_memory.db"

def get_conn():
    return sqlite3.connect(DB_PATH, timeout=10)

def init_db():
    conn = get_conn()
    c = conn.cursor()
    c.executescript('''
        CREATE TABLE IF NOT EXISTS conversations (
            chat_id INTEGER, user_id INTEGER, role TEXT,
            content TEXT, timestamp REAL, message_id INTEGER
        );
        CREATE TABLE IF NOT EXISTS user_memory (
            user_id INTEGER, key TEXT, value TEXT, updated_at REAL,
            PRIMARY KEY (user_id, key)
        );
    ''')
    conn.commit()
    conn.close()

def save_message(chat_id, user_id, role, content):
    conn = get_conn()
    conn.execute("INSERT INTO conversations VALUES (?,?,?,?,?,0)", (chat_id, user_id, role, content, time.time()))
    conn.commit()
    conn.close()

def get_recent_history(chat_id, limit=20):
    conn = get_conn()
    conn.row_factory = sqlite3.Row
    rows = conn.execute("SELECT role, content FROM conversations WHERE chat_id=? ORDER BY timestamp DESC LIMIT ?", (chat_id, limit)).fetchall()
    conn.close()
    return list(reversed([{"role": r["role"], "content": r["content"]} for r in rows]))

def save_memory(user_id, key, value):
    conn = get_conn()
    conn.execute("INSERT INTO user_memory (user_id, key, value, updated_at) VALUES (?,?,?,?) ON CONFLICT(user_id, key) DO UPDATE SET value=?, updated_at=?", (user_id, key, value, time.time(), value, time.time()))
    conn.commit()
    conn.close()

def get_all_memories(user_id):
    conn = get_conn()
    rows = conn.execute("SELECT key, value FROM user_memory WHERE user_id=?", (user_id,)).fetchall()
    conn.close()
    return {r[0]: r[1] for r in rows}

init_db()
