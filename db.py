"""Модуль хранения: SQLite, услуги, записи, резервная копия."""
import sqlite3, datetime, pathlib
ROOT = pathlib.Path(__file__).resolve().parent.parent
PATH = ROOT / "data" / "moyka.db"
SERVICES = [(1, "Мойка кузова", 500, 30), (2, "Комплексная мойка", 1200, 60), (3, "Защитное покрытие", 2500, 90)]

def connect(path=None):
    path = pathlib.Path(path or PATH)
    path.parent.mkdir(exist_ok=True)
    c = sqlite3.connect(path)
    c.row_factory = sqlite3.Row
    c.executescript("""
    CREATE TABLE IF NOT EXISTS service(id INTEGER PRIMARY KEY, name TEXT, price INTEGER, minutes INTEGER);
    CREATE TABLE IF NOT EXISTS booking(id INTEGER PRIMARY KEY, day TEXT, start INTEGER, finish INTEGER, box INTEGER,
      service_id INTEGER REFERENCES service(id), name TEXT, phone TEXT, plate TEXT, status TEXT DEFAULT 'Новая');""")
    c.executemany("INSERT OR IGNORE INTO service VALUES(?,?,?,?)", SERVICES)
    c.commit()
    return c

def backup(c, path=None):
    target = pathlib.Path(path or PATH).parent / f"backup-{datetime.date.today()}.db"
    b = sqlite3.connect(target)
    c.backup(b)
    b.close()
    return target
