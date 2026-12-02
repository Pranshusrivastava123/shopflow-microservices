import os
import sqlite3
import time
import uuid
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

DB_PATH = os.getenv("DB_PATH", "payments.db")


def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with get_conn() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS payments (
                id TEXT PRIMARY KEY,
                order_id INTEGER NOT NULL,
                user_id INTEGER NOT NULL,
                amount REAL NOT NULL,
                method TEXT NOT NULL,
                status TEXT NOT NULL,
                created_at REAL NOT NULL
            )
        """)
        conn.commit()


init_db()


app = FastAPI(title="Payment Service", version="1.0.0")


class PaymentRequest(BaseModel):
    order_id: int
    user_id: int
    amount: float
    method: str = "UPI"
    simulate_failure: bool = False


@app.get("/health")
def health():
    return {"service": "payment-service", "status": "healthy", "port": 8005}


@app.post("/payments/process", status_code=201)
def process_payment(req: PaymentRequest):
    if req.amount <= 0:
        raise HTTPException(status_code=400, detail="Amount must be positive")
    tx_id = f"TXN-{uuid.uuid4().hex[:10].upper()}"
    status = "FAILED" if req.simulate_failure else "SUCCESS"
    with get_conn() as conn:
        conn.execute(
            "INSERT INTO payments (id, order_id, user_id, amount, method, status, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (tx_id, req.order_id, req.user_id, req.amount, req.method.upper(), status, time.time()),
        )
        conn.commit()
    if req.simulate_failure:
        raise HTTPException(status_code=402, detail=f"Payment declined (Transaction {tx_id})")
    return {
        "payment_id": tx_id,
        "order_id": req.order_id,
        "user_id": req.user_id,
        "amount": req.amount,
        "method": req.method.upper(),
        "status": status,
    }


@app.get("/payments")
def list_payments():
    with get_conn() as conn:
        rows = conn.execute("SELECT * FROM payments ORDER BY created_at DESC").fetchall()
    return [dict(r) for r in rows]


@app.get("/payments/{payment_id}")
def get_payment(payment_id: str):
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM payments WHERE id = ?", (payment_id,)).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Payment not found")
    return dict(row)


@app.post("/payments/{payment_id}/refund")
def refund_payment(payment_id: str):
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM payments WHERE id = ?", (payment_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Payment not found")
        if row["status"] != "SUCCESS":
            raise HTTPException(status_code=400, detail="Only successful payments can be refunded")
        conn.execute("UPDATE payments SET status = 'REFUNDED' WHERE id = ?", (payment_id,))
        conn.commit()
        updated = conn.execute("SELECT * FROM payments WHERE id = ?", (payment_id,)).fetchone()
    return dict(updated)
