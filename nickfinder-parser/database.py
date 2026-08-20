import sqlite3
import os
from config import DB_FILE


def get_db():
    return sqlite3.connect(DB_FILE, timeout=10)


def init_db():
    if os.path.exists(DB_FILE):
        with get_db() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT COUNT(*) FROM usernames')
            count = cursor.fetchone()[0]
            print(f"📌 В базе уже {count} юзернеймов")
        return

    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute('''
            CREATE TABLE usernames (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                length INTEGER NOT NULL,
                has_digits INTEGER NOT NULL,
                found_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                status TEXT DEFAULT 'available'
            )
        ''')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_length ON usernames(length)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_digits ON usernames(has_digits)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_status ON usernames(status)')
        conn.commit()
    print("✅ Новая база создана")


def add_username(username):
    try:
        with get_db() as conn:
            cursor = conn.cursor()
            length = len(username)
            has_digits = 1 if any(c.isdigit() for c in username) else 0
            cursor.execute('SELECT 1 FROM usernames WHERE username = ?', (username,))
            if cursor.fetchone():
                return False
            cursor.execute('''
                INSERT INTO usernames (username, length, has_digits, status)
                VALUES (?, ?, ?, 'available')
            ''', (username, length, has_digits))
            conn.commit()
            return True
    except Exception as e:
        print(f"❌ Ошибка записи @{username}: {e}")
        return False


def username_exists(username):
    try:
        with get_db() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT 1 FROM usernames WHERE username = ?', (username,))
            return cursor.fetchone() is not None
    except:
        return False


def get_stats():
    try:
        with get_db() as conn:
            cursor = conn.cursor()
            stats = {}
            cursor.execute('SELECT COUNT(*) FROM usernames')
            stats['total'] = cursor.fetchone()[0]
            cursor.execute('''
                SELECT length, COUNT(*) FROM usernames
                WHERE status = 'available'
                GROUP BY length
            ''')
            stats['by_length'] = {row[0]: row[1] for row in cursor.fetchall()}
            cursor.execute('''
                SELECT has_digits, COUNT(*) FROM usernames
                WHERE status = 'available'
                GROUP BY has_digits
            ''')
            stats['by_digits'] = {row[0]: row[1] for row in cursor.fetchall()}
            return stats
    except:
        return {'total': 0, 'by_length': {}, 'by_digits': {}}


def export_usernames(export_file):
    """Экспортирует все свободные юзернеймы в файл"""
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute('''
            SELECT username, length, has_digits FROM usernames 
            WHERE status = 'available'
            ORDER BY length, username
        ''')
        results = cursor.fetchall()

    if not results:
        print("📭 Нет свободных юзернеймов для экспорта")
        return

    with open(export_file, 'w', encoding='utf-8') as f:
        f.write(f"Свободные юзернеймы ({len(results)} шт.)\n")
        f.write("=" * 40 + "\n\n")
        for username, length, has_digits in results:
            digits = "с цифрами" if has_digits else "без цифр"
            f.write(f"@{username} | {length} букв | {digits}\n")

    print(f"💾 Экспортировано в {export_file}")