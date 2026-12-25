"""Модуль интерфейса: HTML-страницы."""
import datetime
from html import escape as e
from booking import clock, STATUSES

CSS = """body{font:16px/1.5 Arial,sans-serif;background:#f5f7fa;color:#1a2433;max-width:960px;margin:auto;padding:16px}
a{color:#0b63ce}nav{display:flex;gap:16px;flex-wrap:wrap}input,select{box-sizing:border-box;width:100%;max-width:420px;padding:8px;font:inherit;display:block;margin-bottom:8px}
button{background:#0b63ce;color:#fff;border:0;border-radius:8px;padding:8px 24px;font:inherit}.e{color:#b42318}.w{overflow-x:auto}
table{border-collapse:collapse;width:100%}td,th{border:1px solid #c9d1dc;padding:8px;text-align:left}"""

def page(body):
    return f"""<!doctype html><html lang="ru"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Чистый кузов</title><style>{CSS}</style><nav><a href="/"><b>ЧИСТЫЙ КУЗОВ</b></a><a href="/book">Записаться</a><a href="/admin">Для сотрудника</a></nav>{body}</html>"""

def home(services):
    items = "".join(f'<li>{e(s["name"])}: {s["price"]} ₽, {s["minutes"]} мин. <a href="/book?service={s["id"]}">Выбрать</a></li>' for s in services)
    return page(f"<h1>Онлайн-запись на мойку</h1><ul>{items}</ul>")

def book(services, sid, day, free, f=None, error=""):
    f = f or {}
    opts = "".join(f'<option value="{s["id"]}" {"selected" if s["id"]==sid else ""}>{e(s["name"])}, {s["price"]} ₽, {s["minutes"]} мин</option>' for s in services)
    times = "".join(f'<option value="{t}">{clock(t)}</option>' for t in free)
    field = lambda n, t: f'<label>{t}<input name="{n}" required value="{e(f.get(n, ""))}"></label>'
    form = (f'<form method="post" action="/book"><input type="hidden" name="service" value="{sid}"><input type="hidden" name="day" value="{e(day)}">'
            f'<label>Время<select name="start">{times}</select></label>{field("name","Имя")}{field("phone","Телефон")}{field("plate","Госномер")}<button>Записаться</button></form>') if free else "<p>Свободного времени нет, выберите другую дату.</p>"
    return page(f'<h1>Запись</h1><form><label>Услуга<select name="service">{opts}</select></label><label>Дата<input type="date" name="day" value="{e(day)}" min="{datetime.date.today()}"></label><button>Показать время</button></form><p class="e">{e(error)}</p>{form}')

def done(n):
    return page(f"<h1>Вы записаны</h1><p>Номер записи: {n}</p>")

def login(error=""):
    return page(f'<h1>Вход для сотрудника</h1><p class="e">{error}</p><form method="post" action="/login"><label>Пароль<input type="password" name="password"></label><button>Войти</button></form>')

def admin(rows, day, q, total, error=""):
    def status(r):
        o = "".join(f'<option {"selected" if s==r["status"] else ""}>{s}</option>' for s in STATUSES)
        return f'<form method="post" action="/status"><input type="hidden" name="id" value="{r["id"]}"><input type="hidden" name="day" value="{e(day)}"><select name="status">{o}</select><button>Сохранить</button></form>'
    body = "".join(f'<tr><td>{r["id"]}<td>{r["day"]} {clock(r["start"])}<td>{r["box"]}<td>{e(r["name"])}<br>+{r["phone"]}<br>{e(r["plate"])}<td>{e(r["service"])}<td>{status(r)}' for r in rows)
    table = f'<div class="w"><table><tr><th>№<th>Время<th>Бокс<th>Клиент<th>Услуга<th>Статус{body}</table></div>' if rows else "<p>Записей нет.</p>"
    return page(f'<h1>Записи</h1><p class="e">{e(error)}</p><form><label>Дата<input type="date" name="day" value="{e(day)}"></label><label>Поиск по номеру или телефону<input name="q" value="{e(q)}"></label><button>Показать</button></form><p><a href="/book">Добавить вручную</a></p><p><b>Отчёт за {e(day)}:</b> выполнено {total[0]}, выручка {total[1]} ₽</p>{table}')
