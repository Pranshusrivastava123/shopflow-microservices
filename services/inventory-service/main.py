import os
import sqlite3
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

DB_PATH = os.getenv("DB_PATH", "inventory.db")


def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with get_conn() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS inventory (
                product_id INTEGER PRIMARY KEY,
                stock INTEGER NOT NULL,
                reserved INTEGER NOT NULL DEFAULT 0
            )
        """)
        count = conn.execute("SELECT COUNT(*) FROM inventory").fetchone()[0]
        if count == 0:
            seed = [(1, 25, 0), (2, 40, 0), (3, 30, 0), (4, 12, 0), (5, 50, 0)]
            conn.executemany("INSERT INTO inventory (product_id, stock, reserved) VALUES (?, ?, ?)", seed)
        conn.commit()


init_db()


app = FastAPI(title="Inventory Service", version="1.0.0")


class StockAdjustment(BaseModel):
    product_id: int
    quantity: int


@app.get("/health")
def health():
    return {"service": "inventory-service", "status": "healthy", "port": 8003}


@app.get("/inventory")
def list_inventory():
    with get_conn() as conn:
        rows = conn.execute("SELECT * FROM inventory ORDER BY product_id").fetchall()
    return [dict(r) for r in rows]


@app.get("/inventory/{product_id}")
def get_inventory(product_id: int):
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM inventory WHERE product_id = ?", (product_id,)).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Inventory record not found")
    return dict(row)


@app.post("/inventory/restock")
def restock(req: StockAdjustment):
    if req.quantity <= 0:
        raise HTTPException(status_code=400, detail="Quantity must be positive")
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM inventory WHERE product_id = ?", (req.product_id,)).fetchone()
        if row:
            conn.execute("UPDATE inventory SET stock = stock + ? WHERE product_id = ?", (req.quantity, req.product_id))
        else:
            conn.execute("INSERT INTO inventory (product_id, stock, reserved) VALUES (?, ?, 0)", (req.product_id, req.quantity))
        conn.commit()
        updated = conn.execute("SELECT * FROM inventory WHERE product_id = ?", (req.product_id,)).fetchone()
    return dict(updated)


@app.post("/inventory/reserve")
def reserve(req: StockAdjustment):
    if req.quantity <= 0:
        raise HTTPException(status_code=400, detail="Quantity must be positive")
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM inventory WHERE product_id = ?", (req.product_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Product not in inventory")
        if row["stock"] < req.quantity:
            raise HTTPException(status_code=409, detail=f"Insufficient stock. Available: {row['stock']}")
        conn.execute(
            "UPDATE inventory SET stock = stock - ?, reserved = reserved + ? WHERE product_id = ?",
            (req.quantity, req.quantity, req.product_id),
        )
        conn.commit()
        updated = conn.execute("SELECT * FROM inventory WHERE product_id = ?", (req.product_id,)).fetchone()
    return {"reserved": True, **dict(updated)}


@app.post("/inventory/release")
def release(req: StockAdjustment):
    if req.quantity <= 0:
        raise HTTPException(status_code=400, detail="Quantity must be positive")
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM inventory WHERE product_id = ?", (req.product_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Product not in inventory")
        release_qty = min(req.quantity, row["reserved"])
        conn.execute(
            "UPDATE inventory SET stock = stock + ?, reserved = reserved - ? WHERE product_id = ?",
            (release_qty, release_qty, req.product_id),
        )
        conn.commit()
        updated = conn.execute("SELECT * FROM inventory WHERE product_id = ?", (req.product_id,)).fetchone()
    return {"released": True, **dict(updated)}
