import os
import sqlite3
import time
import httpx
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

DB_PATH = os.getenv("DB_PATH", "orders.db")
USER_SERVICE_URL = os.getenv("USER_SERVICE_URL", "http://127.0.0.1:8001")
PRODUCT_SERVICE_URL = os.getenv("PRODUCT_SERVICE_URL", "http://127.0.0.1:8002")
INVENTORY_SERVICE_URL = os.getenv("INVENTORY_SERVICE_URL", "http://127.0.0.1:8003")
PAYMENT_SERVICE_URL = os.getenv("PAYMENT_SERVICE_URL", "http://127.0.0.1:8005")
NOTIFICATION_SERVICE_URL = os.getenv("NOTIFICATION_SERVICE_URL", "http://127.0.0.1:8006")


def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with get_conn() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS orders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                product_id INTEGER NOT NULL,
                product_name TEXT NOT NULL,
                quantity INTEGER NOT NULL,
                total_amount REAL NOT NULL,
                payment_id TEXT,
                status TEXT NOT NULL,
                created_at REAL NOT NULL
            )
        """)
        conn.commit()


init_db()


app = FastAPI(title="Order Service", version="1.0.0")


class OrderRequest(BaseModel):
    user_id: int
    product_id: int
    quantity: int = 1
    payment_method: str = "UPI"
    simulate_payment_failure: bool = False


@app.get("/health")
def health():
    return {"service": "order-service", "status": "healthy", "port": 8004}


@app.post("/orders", status_code=201)
async def create_order(req: OrderRequest):
    if req.quantity <= 0:
        raise HTTPException(status_code=400, detail="Quantity must be positive")

    async with httpx.AsyncClient(timeout=10.0) as client:
        u_resp = await client.get(f"{USER_SERVICE_URL}/users/{req.user_id}")
        if u_resp.status_code != 200:
            raise HTTPException(status_code=404, detail="User not found in user-service")
        user = u_resp.json()

        p_resp = await client.get(f"{PRODUCT_SERVICE_URL}/products/{req.product_id}")
        if p_resp.status_code != 200:
            raise HTTPException(status_code=404, detail="Product not found in product-service")
        product = p_resp.json()
        total_amount = round(product["price"] * req.quantity, 2)

        inv_resp = await client.post(
            f"{INVENTORY_SERVICE_URL}/inventory/reserve",
            json={"product_id": req.product_id, "quantity": req.quantity},
        )
        if inv_resp.status_code != 200:
            raise HTTPException(status_code=inv_resp.status_code, detail=inv_resp.json().get("detail", "Inventory reservation failed"))

        with get_conn() as conn:
            cur = conn.execute(
                "INSERT INTO orders (user_id, product_id, product_name, quantity, total_amount, status, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (req.user_id, req.product_id, product["name"], req.quantity, total_amount, "PENDING_PAYMENT", time.time()),
            )
            conn.commit()
            order_id = cur.lastrowid

        pay_resp = await client.post(
            f"{PAYMENT_SERVICE_URL}/payments/process",
            json={
                "order_id": order_id,
                "user_id": req.user_id,
                "amount": total_amount,
                "method": req.payment_method,
                "simulate_failure": req.simulate_payment_failure,
            },
        )
        if pay_resp.status_code != 201:
            await client.post(
                f"{INVENTORY_SERVICE_URL}/inventory/release",
                json={"product_id": req.product_id, "quantity": req.quantity},
            )
            with get_conn() as conn:
                conn.execute("UPDATE orders SET status = 'CANCELLED_PAYMENT_FAILED' WHERE id = ?", (order_id,))
                conn.commit()
            raise HTTPException(status_code=402, detail="Payment failed; inventory reservation rolled back")

        payment_id = pay_resp.json()["payment_id"]
        with get_conn() as conn:
            conn.execute("UPDATE orders SET status = 'CONFIRMED', payment_id = ? WHERE id = ?", (payment_id, order_id))
            conn.commit()
            order_row = dict(conn.execute("SELECT * FROM orders WHERE id = ?", (order_id,)).fetchone())

        await client.post(
            f"{NOTIFICATION_SERVICE_URL}/notifications/send",
            json={
                "user_id": req.user_id,
                "channel": "EMAIL",
                "subject": f"Order #{order_id} Confirmed!",
                "message": f"Hi {user['name']}, your order for {req.quantity}x {product['name']} (Rs. {total_amount}) is confirmed. Payment ID: {payment_id}.",
            },
        )

    return order_row


@app.get("/orders")
def list_orders():
    with get_conn() as conn:
        rows = conn.execute("SELECT * FROM orders ORDER BY id DESC").fetchall()
    return [dict(r) for r in rows]


@app.get("/orders/{order_id}")
def get_order(order_id: int):
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM orders WHERE id = ?", (order_id,)).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Order not found")
    return dict(row)
