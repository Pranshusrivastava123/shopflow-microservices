import asyncio
import os
import httpx
from fastapi import FastAPI, Request, Response
from fastapi.responses import HTMLResponse

SERVICES = {
    "user-service": os.getenv("USER_SERVICE_URL", "http://127.0.0.1:8001"),
    "product-service": os.getenv("PRODUCT_SERVICE_URL", "http://127.0.0.1:8002"),
    "inventory-service": os.getenv("INVENTORY_SERVICE_URL", "http://127.0.0.1:8003"),
    "order-service": os.getenv("ORDER_SERVICE_URL", "http://127.0.0.1:8004"),
    "payment-service": os.getenv("PAYMENT_SERVICE_URL", "http://127.0.0.1:8005"),
    "notification-service": os.getenv("NOTIFICATION_SERVICE_URL", "http://127.0.0.1:8006"),
}

PREFIX_MAP = {
    "users": "user-service",
    "products": "product-service",
    "inventory": "inventory-service",
    "orders": "order-service",
    "payments": "payment-service",
    "notifications": "notification-service",
}

app = FastAPI(title="ShopFlow API Gateway", version="1.0.0")

DASHBOARD_HTML = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>ShopFlow — Storefront</title>
  <style>
    :root { --bg: #0f172a; --card: #1e293b; --border: #334155; --text: #e2e8f0; --muted: #94a3b8; --accent: #0284c7; --accent-h: #0369a1; --ok: #10b981; --err: #ef4444; }
    * { box-sizing: border-box; }
    body { font-family: system-ui, -apple-system, sans-serif; background: var(--bg); color: var(--text); margin: 0; }
    header { background: #0b1120; border-bottom: 1px solid var(--border); padding: 14px 24px; display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 12px; position: sticky; top: 0; z-index: 10; }
    .brand { font-size: 22px; font-weight: 700; color: #38bdf8; }
    .nav-right { display: flex; flex-wrap: wrap; align-items: center; gap: 10px; }
    .container { max-width: 1200px; margin: 0 auto; padding: 24px; display: grid; grid-template-columns: 1fr 340px; gap: 24px; }
    @media (max-width: 900px) { .container { grid-template-columns: 1fr; } }
    .card, .panel { background: var(--card); border: 1px solid var(--border); border-radius: 12px; padding: 16px; }
    .controls { display: flex; flex-wrap: wrap; gap: 10px; margin-bottom: 16px; align-items: center; }
    .products-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(230px, 1fr)); gap: 16px; }
    .product-card { background: var(--card); border: 1px solid var(--border); border-radius: 12px; padding: 16px; display: flex; flex-direction: column; justify-content: space-between; gap: 10px; }
    .cat-tag { font-size: 11px; text-transform: uppercase; letter-spacing: 0.05em; color: #38bdf8; font-weight: 600; }
    .price { font-size: 18px; font-weight: 700; color: #f8fafc; }
    .stock { font-size: 12px; color: var(--muted); }
    button { background: var(--accent); color: #fff; border: none; padding: 8px 14px; border-radius: 8px; cursor: pointer; font-weight: 600; font-size: 13px; }
    button:hover { background: var(--accent-h); }
    button.secondary { background: #334155; }
    button.secondary:hover { background: #475569; }
    button.pill { background: transparent; border: 1px solid var(--border); color: var(--muted); border-radius: 999px; padding: 6px 12px; }
    button.pill.active { background: var(--accent); border-color: var(--accent); color: #fff; }
    input, select { background: var(--bg); color: var(--text); border: 1px solid #475569; padding: 8px 10px; border-radius: 8px; font-size: 13px; }
    .badge { padding: 3px 9px; border-radius: 999px; font-size: 12px; font-weight: 600; }
    .ok { background: #065f46; color: #6ee7b7; }
    .down { background: #7f1d1d; color: #fca5a5; }
    .tabs { display: flex; gap: 8px; margin-bottom: 14px; border-bottom: 1px solid var(--border); padding-bottom: 10px; }
    .cart-item { display: flex; justify-content: space-between; align-items: center; padding: 8px 0; border-bottom: 1px solid var(--border); font-size: 13px; gap: 8px; }
    table { width: 100%; border-collapse: collapse; font-size: 13px; }
    th, td { text-align: left; padding: 8px; border-bottom: 1px solid var(--border); }
    th { color: var(--muted); }
    .toast { position: fixed; bottom: 20px; right: 20px; background: #1e293b; border: 1px solid #38bdf8; padding: 12px 16px; border-radius: 10px; display: none; max-width: 360px; z-index: 50; box-shadow: 0 10px 25px rgba(0,0,0,0.4); }
    dialog { background: var(--card); color: var(--text); border: 1px solid var(--border); border-radius: 12px; padding: 20px; width: 340px; }
    dialog::backdrop { background: rgba(0,0,0,0.65); }
    .form-col { display: flex; flex-direction: column; gap: 10px; margin-top: 10px; }
  </style>
</head>
<body>
  <header>
    <div class="brand">ShopFlow</div>
    <div class="nav-right">
      <span id="cluster-badge" class="badge ok">Checking...</span>
      <select id="user-select" onchange="onUserChange()"></select>
      <button class="secondary" onclick="document.getElementById('signup-modal').showModal()">+ Sign Up</button>
      <button class="secondary" onclick="document.getElementById('product-modal').showModal()">+ Add Product</button>
    </div>
  </header>

  <div class="container">
    <div>
      <div class="tabs">
        <button class="pill active" onclick="switchTab('store', this)">Storefront</button>
        <button class="pill" onclick="switchTab('orders', this)">Orders</button>
        <button class="pill" onclick="switchTab('notifs', this)">Notifications</button>
        <button class="pill" onclick="switchTab('health', this)">Services (7)</button>
      </div>

      <div id="tab-store">
        <div class="controls">
          <input id="search-box" placeholder="Search products..." oninput="renderProducts()" style="flex:1; min-width:180px;" />
          <div id="cat-pills" style="display:flex; gap:6px; flex-wrap:wrap;"></div>
        </div>
        <div class="products-grid" id="products-grid"></div>
      </div>

      <div id="tab-orders" class="panel" style="display:none;">
        <h3 style="margin-top:0;">Recent Orders</h3>
        <table id="orders-table"><thead><tr><th>ID</th><th>User</th><th>Product</th><th>Qty</th><th>Total</th><th>Payment</th><th>Status</th></tr></thead><tbody></tbody></table>
      </div>

      <div id="tab-notifs" class="panel" style="display:none;">
        <h3 style="margin-top:0;">User Notifications</h3>
        <div id="notifs-list" style="font-size:13px; color:var(--muted);">No notifications yet.</div>
      </div>

      <div id="tab-health" class="products-grid" style="display:none;"></div>
    </div>

    <div class="panel" style="height:fit-content; position:sticky; top:76px;">
      <h3 style="margin-top:0;">Shopping Cart</h3>
      <div id="cart-items" style="color:var(--muted); font-size:13px;">Your cart is empty.</div>
      <div style="margin-top:14px; display:flex; justify-content:space-between; font-weight:700;">
        <span>Total</span><span id="cart-total">Rs. 0</span>
      </div>
      <div class="form-col" style="margin-top:14px;">
        <select id="pay-method">
          <option value="UPI">UPI</option>
          <option value="CARD">CARD</option>
          <option value="NETBANKING">NETBANKING</option>
        </select>
        <label style="font-size:12px; color:var(--muted); display:flex; align-items:center; gap:6px;">
          <input type="checkbox" id="sim-fail" /> Simulate payment failure (test rollback)
        </label>
        <button onclick="checkout()">Checkout Now</button>
      </div>
    </div>
  </div>

  <dialog id="signup-modal">
    <h3 style="margin:0;">Create Account</h3>
    <div class="form-col">
      <input id="su-name" placeholder="Full name" />
      <input id="su-email" type="email" placeholder="Email address" />
      <input id="su-pass" type="password" placeholder="Password" />
      <div style="display:flex; gap:8px; justify-content:flex-end;">
        <button class="secondary" onclick="document.getElementById('signup-modal').close()">Cancel</button>
        <button onclick="registerUser()">Register</button>
      </div>
    </div>
  </dialog>

  <dialog id="product-modal">
    <h3 style="margin:0;">Add New Product</h3>
    <div class="form-col">
      <input id="np-name" placeholder="Product name" />
      <input id="np-cat" placeholder="Category (e.g. Electronics)" />
      <input id="np-price" type="number" placeholder="Price (Rs.)" />
      <input id="np-stock" type="number" placeholder="Initial stock" value="10" />
      <input id="np-desc" placeholder="Short description" />
      <div style="display:flex; gap:8px; justify-content:flex-end;">
        <button class="secondary" onclick="document.getElementById('product-modal').close()">Cancel</button>
        <button onclick="addProduct()">Save Product</button>
      </div>
    </div>
  </dialog>

  <div id="toast" class="toast"></div>

  <script>
    let products = [], inventory = {}, cart = [], selectedCat = 'All';

    function showToast(msg, ok = true) {
      const t = document.getElementById('toast');
      t.style.borderColor = ok ? '#10b981' : '#ef4444';
      t.textContent = msg;
      t.style.display = 'block';
      setTimeout(() => t.style.display = 'none', 4000);
    }

    function switchTab(name, btn) {
      ['store', 'orders', 'notifs', 'health'].forEach(id => {
        document.getElementById('tab-' + id).style.display = id === name ? (id === 'health' ? 'grid' : 'block') : 'none';
      });
      document.querySelectorAll('.tabs .pill').forEach(b => b.classList.remove('active'));
      btn.classList.add('active');
    }

    async function loadAll() {
      const [h, users, prods, inv, orders] = await Promise.all([
        fetch('/api/health').then(r => r.json()),
        fetch('/api/users').then(r => r.json()),
        fetch('/api/products').then(r => r.json()),
        fetch('/api/inventory').then(r => r.json()),
        fetch('/api/orders').then(r => r.json())
      ]);

      const badge = document.getElementById('cluster-badge');
      badge.textContent = h.cluster_status === 'healthy' ? '7/7 Healthy' : 'Degraded';
      badge.className = 'badge ' + (h.cluster_status === 'healthy' ? 'ok' : 'down');

      document.getElementById('tab-health').innerHTML = Object.entries(h.services).map(([name, info]) => `
        <div class="card">
          <div style="font-weight:600;">${name}</div>
          <div style="font-size:12px; color:var(--muted); margin:4px 0;">Port: ${info.port || '-'}</div>
          <span class="badge ${info.status === 'healthy' ? 'ok' : 'down'}">${info.status}</span>
        </div>
      `).join('');

      const userSel = document.getElementById('user-select');
      const prevUser = userSel.value;
      userSel.innerHTML = users.map(u => `<option value="${u.id}">${u.name} (${u.email})</option>`).join('');
      if (prevUser) userSel.value = prevUser;

      products = prods;
      inventory = Object.fromEntries(inv.map(i => [i.product_id, i.stock]));

      const cats = ['All', ...new Set(products.map(p => p.category))];
      document.getElementById('cat-pills').innerHTML = cats.map(c =>
        `<button class="pill ${c === selectedCat ? 'active' : ''}" onclick="selectedCat='${c}'; renderProducts();">${c}</button>`
      ).join('');
      renderProducts();

      document.querySelector('#orders-table tbody').innerHTML = orders.map(o => `
        <tr><td>#${o.id}</td><td>${o.user_id}</td><td>${o.product_name}</td><td>${o.quantity}</td><td>Rs. ${o.total_amount}</td><td>${o.payment_id || '-'}</td><td>${o.status}</td></tr>
      `).join('');

      loadNotifs();
    }

    async function loadNotifs() {
      const uid = document.getElementById('user-select').value;
      if (!uid) return;
      const notifs = await fetch('/api/notifications/user/' + uid).then(r => r.json());
      document.getElementById('notifs-list').innerHTML = notifs.length
        ? notifs.map(n => `<div style="padding:8px 0; border-bottom:1px solid var(--border);"><b>${n.subject}</b><div style="color:var(--text); margin-top:2px;">${n.message}</div></div>`).join('')
        : 'No notifications for this user yet.';
    }

    function onUserChange() { loadNotifs(); }

    function renderProducts() {
      const q = document.getElementById('search-box').value.toLowerCase();
      const filtered = products.filter(p => (selectedCat === 'All' || p.category === selectedCat) && p.name.toLowerCase().includes(q));
      document.getElementById('products-grid').innerHTML = filtered.map(p => {
        const stock = inventory[p.id] ?? 0;
        return `
          <div class="product-card">
            <div>
              <div class="cat-tag">${p.category}</div>
              <div style="font-weight:700; margin:4px 0;">${p.name}</div>
              <div style="font-size:12px; color:var(--muted);">${p.description || ''}</div>
            </div>
            <div>
              <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:10px;">
                <span class="price">Rs. ${p.price}</span>
                <span class="stock">${stock} in stock</span>
              </div>
              <button style="width:100%;" ${stock <= 0 ? 'disabled' : ''} onclick="addToCart(${p.id})">${stock > 0 ? 'Add to Cart' : 'Out of Stock'}</button>
            </div>
          </div>
        `;
      }).join('');
    }

    function addToCart(pid) {
      const prod = products.find(p => p.id === pid);
      const item = cart.find(c => c.id === pid);
      if (item) item.qty += 1;
      else cart.push({ id: pid, name: prod.name, price: prod.price, qty: 1 });
      renderCart();
    }

    function updateQty(pid, delta) {
      const idx = cart.findIndex(c => c.id === pid);
      if (idx === -1) return;
      cart[idx].qty += delta;
      if (cart[idx].qty <= 0) cart.splice(idx, 1);
      renderCart();
    }

    function renderCart() {
      const el = document.getElementById('cart-items');
      if (!cart.length) {
        el.innerHTML = 'Your cart is empty.';
        document.getElementById('cart-total').textContent = 'Rs. 0';
        return;
      }
      let total = 0;
      el.innerHTML = cart.map(c => {
        total += c.price * c.qty;
        return `
          <div class="cart-item">
            <div style="flex:1;"><b>${c.name}</b><div style="color:var(--muted);">Rs. ${c.price} x ${c.qty}</div></div>
            <div style="display:flex; gap:4px;">
              <button class="secondary" style="padding:3px 8px;" onclick="updateQty(${c.id}, -1)">-</button>
              <button class="secondary" style="padding:3px 8px;" onclick="updateQty(${c.id}, 1)">+</button>
            </div>
          </div>
        `;
      }).join('');
      document.getElementById('cart-total').textContent = 'Rs. ' + total;
    }

    async function checkout() {
      if (!cart.length) return showToast('Add a product to your cart first.', false);
      const user_id = Number(document.getElementById('user-select').value);
      const payment_method = document.getElementById('pay-method').value;
      const simulate_payment_failure = document.getElementById('sim-fail').checked;
      for (const item of cart) {
        const res = await fetch('/api/orders', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ user_id, product_id: item.id, quantity: item.qty, payment_method, simulate_payment_failure })
        });
        const data = await res.json();
        if (!res.ok) {
          showToast(data.detail || 'Order failed (Saga rolled back stock).', false);
          await loadAll();
          return;
        }
      }
      cart = [];
      renderCart();
      showToast('Order confirmed!');
      await loadAll();
    }

    async function registerUser() {
      const res = await fetch('/api/users/register', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          name: document.getElementById('su-name').value,
          email: document.getElementById('su-email').value,
          password: document.getElementById('su-pass').value
        })
      });
      const data = await res.json();
      if (!res.ok) return showToast(data.detail || 'Registration failed', false);
      document.getElementById('signup-modal').close();
      showToast('User created: ' + data.name);
      await loadAll();
      document.getElementById('user-select').value = data.id;
      loadNotifs();
    }

    async function addProduct() {
      const res = await fetch('/api/products', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          name: document.getElementById('np-name').value,
          category: document.getElementById('np-cat').value,
          price: Number(document.getElementById('np-price').value),
          description: document.getElementById('np-desc').value
        })
      });
      const prod = await res.json();
      if (!res.ok) return showToast(prod.detail || 'Could not add product', false);
      await fetch('/api/inventory/restock', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ product_id: prod.id, quantity: Number(document.getElementById('np-stock').value) })
      });
      document.getElementById('product-modal').close();
      showToast('Added product: ' + prod.name);
      await loadAll();
    }

    loadAll();
  </script>
</body>
</html>
"""


@app.get("/", response_class=HTMLResponse)
def dashboard():
    return DASHBOARD_HTML


@app.get("/health")
def self_health():
    return {"service": "api-gateway", "status": "healthy", "port": 8000}


@app.get("/api/health")
async def cluster_health():
    async def check(name: str, url: str):
        try:
            async with httpx.AsyncClient(timeout=3.0) as client:
                r = await client.get(f"{url}/health")
                return name, r.json()
        except Exception as exc:
            return name, {"service": name, "status": "unreachable", "error": str(exc)}

    results = await asyncio.gather(*(check(n, u) for n, u in SERVICES.items()))
    services_status = {"api-gateway": {"service": "api-gateway", "status": "healthy", "port": 8000}}
    services_status.update(dict(results))
    all_ok = all(v.get("status") == "healthy" for v in services_status.values())
    return {"cluster_status": "healthy" if all_ok else "degraded", "total_services": len(services_status), "services": services_status}


@app.api_route("/api/{resource}", methods=["GET", "POST", "PUT", "DELETE"])
@app.api_route("/api/{resource}/{path:path}", methods=["GET", "POST", "PUT", "DELETE"])
async def proxy(resource: str, request: Request, path: str = ""):
    service_name = PREFIX_MAP.get(resource)
    if not service_name:
        return Response(content='{"detail":"Unknown service route"}', status_code=404, media_type="application/json")
    target_base = SERVICES[service_name]
    target_url = f"{target_base}/{resource}" + (f"/{path}" if path else "")
    body = await request.body()
    async with httpx.AsyncClient(timeout=15.0) as client:
        resp = await client.request(
            method=request.method,
            url=target_url,
            params=request.query_params,
            content=body,
            headers={"content-type": request.headers.get("content-type", "application/json")},
        )
    return Response(content=resp.content, status_code=resp.status_code, media_type=resp.headers.get("content-type", "application/json"))