import sqlite3
import os
from datetime import datetime

DB_FILE = "letters.db"

def get_db():
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    c = conn.cursor()
    c.execute('''
        CREATE TABLE IF NOT EXISTS letters (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            content TEXT NOT NULL,
            stamp TEXT NOT NULL,
            status TEXT DEFAULT 'active',
            sender_ip TEXT,
            sender_name TEXT DEFAULT 'Anonymous',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    c.execute('''
        CREATE TABLE IF NOT EXISTS visits (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ip_address TEXT,
            user_agent TEXT,
            page TEXT,
            visited_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    conn.commit()
    conn.close()

def log_visit(ip_address, user_agent, page):
    conn = get_db()
    c = conn.cursor()
    c.execute('INSERT INTO visits (ip_address, user_agent, page) VALUES (?, ?, ?)', (ip_address, user_agent, page))
    conn.commit()
    conn.close()

def create_letter(content, stamp, sender_ip=None, sender_name="Anonymous"):
    conn = get_db()
    c = conn.cursor()
    c.execute('INSERT INTO letters (content, stamp, sender_ip, sender_name) VALUES (?, ?, ?, ?)', (content, stamp, sender_ip, sender_name))
    conn.commit()
    conn.close()

def get_all_letters():
    conn = get_db()
    c = conn.cursor()
    c.execute('SELECT * FROM letters ORDER BY created_at DESC')
    letters = [dict(row) for row in c.fetchall()]
    conn.close()
    return letters

def update_letter_status(letter_id, status):
    conn = get_db()
    c = conn.cursor()
    c.execute('UPDATE letters SET status = ? WHERE id = ?', (status, letter_id))
    conn.commit()
    conn.close()

def delete_letter(letter_id):
    conn = get_db()
    c = conn.cursor()
    c.execute('DELETE FROM letters WHERE id = ?', (letter_id,))
    conn.commit()
    conn.close()

def get_analytics():
    conn = get_db()
    c = conn.cursor()
    
    # Total visits
    c.execute('SELECT COUNT(*) FROM visits')
    total_visits = c.fetchone()[0]
    
    # Unique visitors (by IP)
    c.execute('SELECT COUNT(DISTINCT ip_address) FROM visits')
    unique_visitors = c.fetchone()[0]
    
    # Total letters
    c.execute('SELECT COUNT(*) FROM letters')
    total_letters = c.fetchone()[0]
    
    # Active letters
    c.execute("SELECT COUNT(*) FROM letters WHERE status = 'active'")
    active_letters = c.fetchone()[0]
    
    # Recent visits
    c.execute('SELECT ip_address, user_agent, page, visited_at FROM visits ORDER BY visited_at DESC LIMIT 10')
    recent_visits = [dict(row) for row in c.fetchall()]
    
    conn.close()
    return {
        "total_visits": total_visits,
        "unique_visitors": unique_visitors,
        "total_letters": total_letters,
        "active_letters": active_letters,
        "recent_visits": recent_visits
    }
