import asyncio
import random
import string
import sqlite3
import os
import time
from datetime import datetime, timedelta
from telethon import TelegramClient
from telethon.tl.functions.account import CheckUsernameRequest
from telethon.errors import FloodWaitError
from config import API_ID, API_HASH, SESSION_NAME, DB_FILE


CHECK_DELAY = 3.0
WORK_DURATION = 30 * 60
REST_DURATION = 20 * 60
MAX_CHECKS_PER_SESSION = 600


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



CONSONANTS = 'bcdfghjklmnpqrstvwxz'
VOWELS = 'aeiouy'

WORDS_5 = [
    'apple', 'brain', 'candy', 'dream', 'eagle',
    'frost', 'grace', 'happy', 'ideal', 'joker',
    'kings', 'lucky', 'magic', 'night', 'oasis',
    'pixel', 'queen', 'racer', 'stone', 'tiger',
    'ultra', 'vivid', 'water', 'xenon', 'youth',
    'zebra', 'blitz', 'chill', 'dance', 'elite',
    'flame', 'glide', 'heart', 'light', 'mango',
    'nerdy', 'olive', 'prime', 'radar', 'smart',
    'trust', 'unity', 'vigor', 'worth', 'yummy',
]

WORDS_6 = [
    'animal', 'beauty', 'bridge', 'castle', 'circle',
    'cosmic', 'crystal', 'dancer', 'desert', 'dragon',
    'dreams', 'energy', 'falcon', 'flower', 'forest',
    'galaxy', 'garden', 'gentle', 'golden', 'harmony',
    'heroes', 'honest', 'impact', 'island', 'jungle',
    'knight', 'legend', 'liberty', 'liquid', 'magic',
    'memory', 'mighty', 'minute', 'mystic', 'nature',
    'ocean', 'palace', 'paradox', 'photon', 'planet',
    'plasma', 'prince', 'python', 'radiant', 'rocket',
    'silent', 'silver', 'simple', 'smooth', 'solar',
    'spirit', 'spring', 'summer', 'sunset', 'system',
    'temple', 'timber', 'travel', 'unique', 'valley',
    'violet', 'warrior', 'winter', 'wisdom', 'wonder',
    'zenith', 'twilight',
]

SYLLABLES = [
    'ba', 'be', 'bi', 'bo', 'bu', 'da', 'de', 'di', 'do', 'du',
    'fa', 'fe', 'fi', 'fo', 'fu', 'ga', 'ge', 'gi', 'go', 'gu',
    'ha', 'he', 'hi', 'ho', 'hu', 'ka', 'ke', 'ki', 'ko', 'ku',
    'la', 'le', 'li', 'lo', 'lu', 'ma', 'me', 'mi', 'mo', 'mu',
    'na', 'ne', 'ni', 'no', 'nu', 'pa', 'pe', 'pi', 'po', 'pu',
    'ra', 're', 'ri', 'ro', 'ru', 'sa', 'se', 'si', 'so', 'su',
    'ta', 'te', 'ti', 'to', 'tu', 'va', 've', 'vi', 'vo', 'vu',
    'bra', 'bro', 'bru', 'cra', 'cro', 'cru',
    'dra', 'dro', 'dru', 'fra', 'fre', 'fri', 'fro',
    'gra', 'gre', 'gri', 'gro', 'gru', 'kra', 'kro',
    'pla', 'ple', 'pli', 'plo', 'pra', 'pre', 'pri', 'pro',
    'sla', 'sle', 'sli', 'slo', 'sta', 'ste', 'sti', 'sto',
    'tra', 'tre', 'tri', 'tro', 'vra', 'vre', 'vri', 'vro',
]


def generate_username(length, with_digits):
    words = WORDS_5 if length == 5 else WORDS_6

    if random.random() < 0.3:
        word = random.choice(words)
        if len(word) == length:
            username = word
        elif len(word) < length:
            username = word + ''.join(random.choices('aeiou', k=length - len(word)))
        else:
            username = word[:length]

        if with_digits and random.random() < 0.3:
            pos = random.randint(1, length - 1)
            username = username[:pos] + random.choice('123456789') + username[pos + 1:]
        return username

    if random.random() < 0.4:
        result = ''
        while len(result) < length:
            syl = random.choice(SYLLABLES)
            if len(result) + len(syl) <= length:
                result += syl
            else:
                result += random.choice(VOWELS)
                break

        while len(result) < length:
            result += random.choice(VOWELS)

        username = result[:length]

        if with_digits and random.random() < 0.3:
            pos = random.randint(1, length - 1)
            username = username[:pos] + random.choice('123456789') + username[pos + 1:]
        return username

    result = ''
    for i in range(length):
        result += random.choice(VOWELS if i % 2 else CONSONANTS)

    if result[-1] not in VOWELS:
        result = result[:length - 1] + random.choice(VOWELS)

    username = result[:length]

    if with_digits and random.random() < 0.3:
        pos = random.randint(1, length - 1)
        username = username[:pos] + random.choice('123456789') + username[pos + 1:]
    return username


def generate_batch(count, length, with_digits):
    seen = set()
    result = []
    attempts = 0

    while len(result) < count and attempts < count * 10:
        attempts += 1
        username = generate_username(length, with_digits)
        if username not in seen and len(username) == length and not username_exists(username):
            seen.add(username)
            result.append(username)

    return result


async def check_username(client, username, mode_name):
    try:
        result = await client(CheckUsernameRequest(username))
        if result:
            if add_username(username):
                print(f"✅ [{mode_name}] @{username} сохранен!")
            return True
        return False

    except FloodWaitError as e:
        wait = e.seconds
        print(f"⏳ [{mode_name}] FLOOD! Жду {wait} сек ({wait // 60} мин)")


        if wait > 300:
            print(f"🛑 [{mode_name}] Длинный флуд! Отдыхаю {wait // 60} минут...")
            await asyncio.sleep(wait)
            print(f"✅ [{mode_name}] Продолжаем!")
        else:
            for rem in range(wait, 0, -10):
                print(f"⏳ Осталось {rem} сек...", end='\r')
                await asyncio.sleep(10)
            print("\n✅ Продолжаем!")

        return await check_username(client, username, mode_name)

    except Exception as e:
        if 'Nobody is using' in str(e) or 'username is unacceptable' in str(e):

            if add_username(username):
                print(f"✅ [{mode_name}] @{username} сохранен!")
            return True
        else:
            print(f"❌ [{mode_name}] Ошибка @{username}: {str(e)[:80]}")
            return False


async def search_mode(client, length, with_digits, mode_name):
    print(f"\n{'=' * 50}")
    print(f"🔍 РЕЖИМ: {mode_name}")
    print(f"   Длина: {length} | Цифры: {'Да' if with_digits else 'Нет'}")
    print(f"   Работа: {WORK_DURATION // 60} мин | Отдых: {REST_DURATION // 60} мин")
    print(f"   Задержка: {CHECK_DELAY} сек")
    print(f"{'=' * 50}")

    total_checked = 0
    total_found = 0
    session_checks = 0
    start_time = time.time()

    while True:

        elapsed = time.time() - start_time

        if elapsed >= WORK_DURATION:
            print(f"\n💤 [{mode_name}] Работал {WORK_DURATION // 60} мин. Отдыхаю {REST_DURATION // 60} мин...")


            for remaining in range(REST_DURATION, 0, -30):
                print(f"⏳ [{mode_name}] Отдых: {remaining // 60} мин {remaining % 60} сек...", end='\r')
                await asyncio.sleep(30)
            print(f"\n✅ [{mode_name}] Отдохнул! Продолжаю работу!")


            start_time = time.time()
            session_checks = 0


        batch = generate_batch(20, length, with_digits)
        if not batch:
            print(f"⚠️ [{mode_name}] Нет новых комбинаций!")
            break

        for username in batch:
            total_checked += 1
            session_checks += 1

            if await check_username(client, username, mode_name):
                total_found += 1

            if total_checked % 50 == 0:
                stats = get_stats()
                print(f"⏳ [{mode_name}] Проверено: {total_checked} | Найдено: {total_found} | В базе: {stats['total']}")


            await asyncio.sleep(CHECK_DELAY)

    print(f"📊 [{mode_name}] Завершено! Проверено: {total_checked} | Найдено: {total_found}")
    return total_checked, total_found


async def main():
    print("""
    ═══════════════════════════════════════════════════
     ПАРСЕР (ЗАЩИЩЁННЫЙ)
     Задержка 3 сек между запросами
     Работа 30 мин → Отдых 20 мин
     Авто-обработка флуда
    ═══════════════════════════════════════════════════
    """)

    init_db()

    client = TelegramClient(SESSION_NAME, API_ID, API_HASH)
    await client.start()

    modes = [
        {'length': 5, 'digits': False, 'name': '5 без цифр'},
        {'length': 5, 'digits': True, 'name': '5 с цифрами'},
        {'length': 6, 'digits': False, 'name': '6 без цифр'},
        {'length': 6, 'digits': True, 'name': '6 с цифрами'},
    ]

    print(f"📌 Режимы работы:")
    for mode in modes:
        print(f"   • {mode['name']}")
    print("=" * 50)

    tasks = []
    for mode in modes:
        task = asyncio.create_task(
            search_mode(
                client,
                mode['length'],
                mode['digits'],
                mode['name']
            )
        )
        tasks.append(task)

    results = await asyncio.gather(*tasks)

    total_checked = sum(r[0] for r in results)
    total_found = sum(r[1] for r in results)

    stats = get_stats()
    print("\n" + "═" * 50)
    print("📊 ИТОГОВАЯ СТАТИСТИКА:")
    print(f"   Всего проверено: {total_checked}")
    print(f"   Всего найдено: {total_found}")
    print(f"   Всего в базе: {stats['total']}")
    print(f"\n📏 По длине:")
    for length, count in stats.get('by_length', {}).items():
        print(f"   {length} букв: {count}")
    print(f"\n🔢 По цифрам:")
    print(f"   С цифрами: {stats['by_digits'].get(1, 0)}")
    print(f"   Без цифр: {stats['by_digits'].get(0, 0)}")

    await client.disconnect()
    print("\n✅ Парсер завершил работу!")


if __name__ == "__main__":
    asyncio.run(main())