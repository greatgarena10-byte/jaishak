"""Модуль входа: пароль из переменной окружения, сессии в памяти."""
import os, secrets
PASSWORD = os.environ.get("ADMIN_PASSWORD") or secrets.token_urlsafe(8)
SESSIONS = set()

def login(password):
    if secrets.compare_digest(password.encode(), PASSWORD.encode()):
        token = secrets.token_hex(16)
        SESSIONS.add(token)
        return token

def is_staff(cookie):
    return any(p.strip().removeprefix("sid=") in SESSIONS for p in (cookie or "").split(";"))
