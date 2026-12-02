import os
import sqlite3
from typing import Optional
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

DB_PATH = os.getenv("DB_PATH", "products.db")


def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with get_conn() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS products (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                category TEXT NOT NULL,
                price REAL NOT NULL,
                description TEXT DEFAULT ''
            )
        """)
        count = conn.execute("SELECT COUNT(*) FROM products").fetchone()[0]
        if count == 0:
            seed = [
                ("Mechanical Keyboard", "Electronics", 3499.0, "RGB tactile wireless mechanical keyboard"),
                ("Wireless Ergonomic Mouse", "Electronics", 1499.0, "Silent click multi-device Bluetooth mouse"),
                ("USB-C 7-in-1 Hub", "Accessories", 1999.0, "HDMI 4K, 100W PD, SD card & USB 3.0"),
                ("27-inch IPS Monitor", "Displays", 16999.0, "QHD 144Hz anti-glare developer monitor"),
                ("Aluminum Laptop Stand", "Accessories", 1199.0, "Foldable ergonomic cooling stand"),
            ]
            conn.executemany(
                "INSERT INTO products (name, category, price, description) VALUES (?, ?, ?, ?)",
                seed,
            )
        conn.commit()


init_db()


app = FastAPI(title="Product Catalog Service", version="1.0.0")


class ProductCreate(BaseModel):
    name: str
    category: str
    price: float
    description: str = ""


class ProductUpdate(BaseModel):
    name: Optional[str] = None
    category: Optional[str] = None
    price: Optional[float] = None
    description: Optional[str] = None


@app.get("/health")
def health():
    return {"service": "product-service", "status": "healthy", "port": 8002}


@app.get("/products")
def list_products(category: Optional[str] = None):
    with get_conn() as conn:
        if category:
            rows = conn.execute("SELECT * FROM products WHERE LOWER(category) = LOWER(?) ORDER BY id", (category,)).fetchall()
        else:
            rows = conn.execute("SELECT * FROM products ORDER BY id").fetchall()
    return [dict(r) for r in rows]


@app.get("/products/{product_id}")
def get_product(product_id: int):
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM products WHERE id = ?", (product_id,)).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Product not found")
    return dict(row)


@app.post("/products", status_code=201)
def create_product(req: ProductCreate):
    with get_conn() as conn:
        cur = conn.execute(
            "INSERT INTO products (name, category, price, description) VALUES (?, ?, ?, ?)",
            (req.name, req.category, req.price, req.description),
        )
        conn.commit()
        pid = cur.lastrowid
        row = conn.execute("SELECT * FROM products WHERE id = ?", (pid,)).fetchone()
    return dict(row)


@app.put("/products/{product_id}")
def update_product(product_id: int, req: ProductUpdate):
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM products WHERE id = ?", (product_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Product not found")
        name = req.name if req.name is not None else row["name"]
        category = req.category if req.category is not None else row["category"]
        price = req.price if req.price is not None else row["price"]
        description = req.description if req.description is not None else row["description"]
        conn.execute(
            "UPDATE products SET name = ?, category = ?, price = ?, description = ? WHERE id = ?",
            (name, category, price, description, product_id),
        )
        conn.commit()
        updated = conn.execute("SELECT * FROM products WHERE id = ?", (product_id,)).fetchone()
    return dict(updated)


@app.delete("/products/{product_id}")
def delete_product(product_id: int):
    with get_conn() as conn:
        cur = conn.execute("DELETE FROM products WHERE id = ?", (product_id,))
        conn.commit()
        if cur.rowcount == 0:
            raise HTTPException(status_code=404, detail="Product not found")
    return {"deleted": True, "product_id": product_id}
