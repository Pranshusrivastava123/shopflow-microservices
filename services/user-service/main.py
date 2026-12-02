import hashlib
import hmac
import os
import sqlite3
import time
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

DB_PATH = os.getenv("DB_PATH", "users.db")
SECRET_KEY = os.getenv("JWT_SECRET", "shopflow-local-dev-secret")


def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode("utf-8")).hexdigest()


def make_token(user_id: int, email: str) -> str:
    payload = f"{user_id}:{email}:{int(time.time())}"
    sig = hmac.new(SECRET_KEY.encode(), payload.encode(), hashlib.sha256).hexdigest()[:16]
    return f"{payload}:{sig}"


def init_db():
    with get_conn() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                email TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                role TEXT DEFAULT 'customer',
                created_at REAL NOT NULL
            )
        """)
        existing = conn.execute("SELECT id FROM users WHERE email = ?", ("rahul@example.com",)).fetchone()
        if not existing:
            conn.execute(
                "INSERT INTO users (name, email, password_hash, role, created_at) VALUES (?, ?, ?, ?, ?)",
                ("Rahul Sharma", "rahul@example.com", hash_password("password123"), "customer", time.time()),
            )
        conn.commit()


init_db()


app = FastAPI(title="User Service", version="1.0.0")


class RegisterRequest(BaseModel):
    name: str
    email: str
    password: str


class LoginRequest(BaseModel):
    email: str
    password: str


@app.get("/health")
def health():
    return {"service": "user-service", "status": "healthy", "port": 8001}


@app.post("/users/register", status_code=201)
def register(req: RegisterRequest):
    with get_conn() as conn:
        existing = conn.execute("SELECT id FROM users WHERE email = ?", (req.email,)).fetchone()
        if existing:
            raise HTTPException(status_code=409, detail="Email already registered")
        cur = conn.execute(
            "INSERT INTO users (name, email, password_hash, role, created_at) VALUES (?, ?, ?, ?, ?)",
            (req.name, req.email, hash_password(req.password), "customer", time.time()),
        )
        conn.commit()
        user_id = cur.lastrowid
    return {"id": user_id, "name": req.name, "email": req.email, "role": "customer"}


@app.post("/users/login")
def login(req: LoginRequest):
    with get_conn() as conn:
        user = conn.execute("SELECT * FROM users WHERE email = ?", (req.email,)).fetchone()
        if not user or user["password_hash"] != hash_password(req.password):
            raise HTTPException(status_code=401, detail="Invalid email or password")
    return {
        "access_token": make_token(user["id"], user["email"]),
        "token_type": "bearer",
        "user": {"id": user["id"], "name": user["name"], "email": user["email"], "role": user["role"]},
    }


@app.get("/users")
def list_users():
    with get_conn() as conn:
        rows = conn.execute("SELECT id, name, email, role, created_at FROM users ORDER BY id").fetchall()
    return [dict(r) for r in rows]


@app.get("/users/{user_id}")
def get_user(user_id: int):
    with get_conn() as conn:
        row = conn.execute("SELECT id, name, email, role, created_at FROM users WHERE id = ?", (user_id,)).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="User not found")
    return dict(row)
