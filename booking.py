"""Модуль записи: проверка данных, свободное время, статусы, отчёт."""
import datetime, re
BOXES, OPEN, CLOSE, STEP = 3, 8 * 60, 21 * 60, 30
STATUSES = ["Новая", "Подтверждена", "Выполнена", "Отменена", "Неявка"]
FREE = ("Отменена", "Неявка")

def clock(m):
    return f"{m // 60:02}:{m % 60:02}"

def free_box(c, day, start, finish, skip=0):
    busy = {r["box"] for r in c.execute(
        "SELECT box FROM booking WHERE day=? AND start<? AND finish>? AND id<>? AND status NOT IN (?,?)",
        (day, finish, start, skip, *FREE))}
    return next((b for b in range(1, BOXES + 1) if b not in busy), None)

def slots(c, day, service_id, now=None):
    now = now or datetime.datetime.now()
    s = c.execute("SELECT * FROM service WHERE id=?", (service_id,)).fetchone()
    try:
        d = datetime.date.fromisoformat(day)
    except ValueError:
        return []
    if not s or d < now.date():
        return []
    return [t for t in range(OPEN, CLOSE - s["minutes"] + 1, STEP)
            if (d > now.date() or t > now.hour * 60 + now.minute) and free_box(c, day, t, t + s["minutes"])]

def create(c, f, now=None):
    """Возвращает (номер, None) или (None, текст ошибки)."""
    name, plate = f.get("name", "").strip(), f.get("plate", "").strip().upper()
    phone = re.sub(r"[\s()+-]", "", f.get("phone", ""))
    if not (name and plate):
        return None, "Укажите имя и госномер"
    if not re.fullmatch(r"[78]\d{10}", phone):
        return None, "Укажите телефон в формате +7 и 10 цифр"
    try:
        sid, start = int(f["service"]), int(f["start"])
    except (KeyError, ValueError):
        return None, "Выберите услугу и время"
    with c:
        c.execute("BEGIN IMMEDIATE")
        day = f.get("day", "")
        if start not in slots(c, day, sid, now):
            return None, "Это время недоступно, выберите другое"
        finish = start + c.execute("SELECT minutes FROM service WHERE id=?", (sid,)).fetchone()[0]
        cur = c.execute("INSERT INTO booking(day,start,finish,box,service_id,name,phone,plate) VALUES(?,?,?,?,?,?,?,?)",
                        (day, start, finish, free_box(c, day, start, finish), sid, name[:60], "7" + phone[1:], plate[:12]))
    return cur.lastrowid, None

def set_status(c, bid, status):
    if status not in STATUSES:
        return "Неизвестный статус"
    with c:
        c.execute("BEGIN IMMEDIATE")
        r = c.execute("SELECT * FROM booking WHERE id=?", (bid,)).fetchone()
        if not r:
            return "Запись не найдена"
        box = r["box"]
        if r["status"] in FREE and status not in FREE:
            box = free_box(c, r["day"], r["start"], r["finish"], r["id"])
            if not box:
                return "Время уже занято другой записью"
        c.execute("UPDATE booking SET status=?, box=? WHERE id=?", (status, box, bid))

def listing(c, day, query=""):
    digits = re.sub(r"\D", "", query)
    if query:
        return c.execute("""SELECT b.*, s.name service FROM booking b JOIN service s ON s.id=b.service_id
            WHERE b.id=? OR (?<>'' AND b.phone LIKE ?) ORDER BY day,start""",
            (digits or 0, digits, f"%{digits[-10:]}%")).fetchall()
    return c.execute("""SELECT b.*, s.name service FROM booking b JOIN service s ON s.id=b.service_id
        WHERE day=? ORDER BY start,box""", (day,)).fetchall()

def report(c, day):
    return tuple(c.execute("""SELECT COUNT(*), COALESCE(SUM(s.price),0) FROM booking b
        JOIN service s ON s.id=b.service_id WHERE day=? AND status='Выполнена'""", (day,)).fetchone())
