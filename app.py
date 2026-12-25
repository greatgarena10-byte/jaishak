"""Веб-сервер и маршруты. Запуск: python src/app.py"""
import datetime, os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qsl
import auth, booking, db, views

class App(BaseHTTPRequestHandler):
    def send(self, html="", code=200, **headers):
        self.send_response(code)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        for k, v in headers.items():
            self.send_header(k.replace("_", "-"), v)
        self.end_headers()
        self.wfile.write(html.encode())

    def go(self, url, **h):
        self.send(code=303, Location=url, **h)

    def booking_page(self, c, f, error=""):
        services = c.execute("SELECT * FROM service").fetchall()
        sid = int(f["service"]) if f.get("service", "").isdecimal() else 1
        day = f.get("day") or str(datetime.date.today())
        self.send(views.book(services, sid, day, booking.slots(c, day, sid), f, error))

    def admin_page(self, c, f, error=""):
        day = f.get("day") or str(datetime.date.today())
        q = f.get("q", "")
        self.send(views.admin(booking.listing(c, day, q), day, q, booking.report(c, day), error))

    def do_GET(self):
        url = urlparse(self.path)
        f, c = dict(parse_qsl(url.query)), db.connect()
        try:
            if url.path == "/":
                self.send(views.home(c.execute("SELECT * FROM service").fetchall()))
            elif url.path == "/book":
                self.booking_page(c, f)
            elif url.path == "/admin":
                self.admin_page(c, f) if auth.is_staff(self.headers["Cookie"]) else self.send(views.login())
            else:
                self.send(views.page("<h1>Страница не найдена</h1>"), 404)
        finally:
            c.close()

    def do_POST(self):
        size = min(int(self.headers.get("Content-Length") or 0), 10000)
        f, c = dict(parse_qsl(self.rfile.read(size).decode())), db.connect()
        try:
            if self.path == "/book":
                number, error = booking.create(c, f)
                self.booking_page(c, f, error) if error else self.send(views.done(number))
            elif self.path == "/login":
                token = auth.login(f.get("password", ""))
                if token:
                    self.go("/admin", Set_Cookie=f"sid={token}; HttpOnly; SameSite=Strict")
                else:
                    self.send(views.login("Неверный пароль"), 401)
            elif self.path == "/status" and auth.is_staff(self.headers["Cookie"]):
                i = f.get("id", "")
                error = booking.set_status(c, int(i) if i.isdecimal() else 0, f.get("status"))
                self.admin_page(c, f, error or "")
            else:
                self.send(views.login("Войдите как сотрудник"), 403)
        finally:
            c.close()

if __name__ == "__main__":
    c = db.connect(); db.backup(c); c.close()
    port = int(os.environ.get("PORT", 8000))
    if not os.environ.get("ADMIN_PASSWORD"):
        print("Пароль администратора на этот запуск:", auth.PASSWORD)
    print(f"Откройте http://127.0.0.1:{port}")
    ThreadingHTTPServer(("127.0.0.1", port), App).serve_forever()
