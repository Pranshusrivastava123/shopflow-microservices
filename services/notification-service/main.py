import os
import sqlite3
import time
from fastapi import FastAPI
from pydantic import BaseModel

DB_PATH = os.getenv("DB_PATH", "notifications.db")


def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with get_conn() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS notifications (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                channel TEXT NOT NULL,
                subject TEXT NOT NULL,
                message TEXT NOT NULL,
                status TEXT NOT NULL,
                created_at REAL NOT NULL
            )
        """)
        conn.commit()


init_db()


app = FastAPI(title="Notification Service", version="1.0.0")


class NotificationRequest(BaseModel):
    user_id: int
    channel: str = "EMAIL"
    subject: str
    message: str


@app.get("/health")
def health():
    return {"service": "notification-service", "status": "healthy", "port": 8006}


@app.post("/notifications/send", status_code=201)
def send_notification(req: NotificationRequest):
    with get_conn() as conn:
        cur = conn.execute(
            "INSERT INTO notifications (user_id, channel, subject, message, status, created_at) VALUES (?, ?, ?, ?, ?, ?)",
            (req.user_id, req.channel.upper(), req.subject, req.message, "DELIVERED", time.time()),
        )
        conn.commit()
        row = conn.execute("SELECT * FROM notifications WHERE id = ?", (cur.lastrowid,)).fetchone()
    return dict(row)


@app.get("/notifications")
def list_notifications():
    with get_conn() as conn:
        rows = conn.execute("SELECT * FROM notifications ORDER BY id DESC").fetchall()
    return [dict(r) for r in rows]


@app.get("/notifications/user/{user_id}")
def get_user_notifications(user_id: int):
    with get_conn() as conn:
        rows = conn.execute("SELECT * FROM notifications WHERE user_id = ? ORDER BY id DESC", (user_id,)).fetchall()
    return [dict(r) for r in rows]
