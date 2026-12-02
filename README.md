# ShopFlow — 7-Microservices Localhost Project

A complete, beginner-friendly **7-microservice** e-commerce platform built with **FastAPI** and **SQLite (database-per-service)**, ready to run on `localhost` and push to **GitHub** (includes GitHub Actions CI!).

## Architecture (7 Microservices)

| # | Service | Localhost URL | Responsibility |
|---|---------|---------------|----------------|
| 1 | `api-gateway` | `http://localhost:8000` | Single entry point, routing proxy, cluster health & Web UI |
| 2 | `user-service` | `http://localhost:8001` | User registration, login tokens, profile lookup |
| 3 | `product-service` | `http://localhost:8002` | Product catalog CRUD (pre-seeded with 5 items) |
| 4 | `inventory-service` | `http://localhost:8003` | Stock tracking, reservation, and rollback release |
| 5 | `order-service` | `http://localhost:8004` | Order checkout orchestration (Saga pattern) |
| 6 | `payment-service` | `http://localhost:8005` | Payment processing (`UPI`, `CARD`, `NETBANKING`) & refunds |
| 7 | `notification-service` | `http://localhost:8006` | Order confirmation notification logs |

---

## Step 1: Run on Localhost (No Docker Needed)

1. **Install Python 3.10+** (from [python.org](https://www.python.org/downloads/)).
2. **Open terminal inside this folder and install packages:**
   ```bash
   pip install -r requirements.txt
   ```
3. **Start all 7 microservices:**
   - **Windows:** Double-click `start_local.bat` (or run `start_local.bat` in Command Prompt).
   - **Mac / Linux:**
     ```bash
     chmod +x start_local.sh stop_local.sh
     ./start_local.sh
     ```
4. **Open in your browser:**
   - Web Dashboard: `http://localhost:8000`
   - Cluster Health: `http://localhost:8000/api/health`
   - Swagger API Docs: `http://localhost:8001/docs` to `http://localhost:8006/docs`
5. **Run automated test:**
   ```bash
   python test_e2e.py
   ```

## Step 2: Run with Docker Compose (Optional)

```bash
docker compose up --build
```

## Step 3: Push / Deploy to GitHub

1. Create a new empty repository on [github.com](https://github.com/new) (e.g. `shopflow-microservices`).
2. Run these commands inside the project folder:
   ```bash
   git init
   git add .
   git commit -m "Initial commit: 7 microservices localhost project"
   git branch -M main
   git remote add origin https://github.com/<YOUR_USERNAME>/<YOUR_REPO>.git
   git push -u origin main
   ```
3. Go to the **Actions** tab on your GitHub repository — GitHub Actions (`.github/workflows/ci.yml`) will automatically start all 7 microservices and run `test_e2e.py`!
