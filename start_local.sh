#!/usr/bin/env bash
set -e
mkdir -p .pids logs data

echo "Starting 7 ShopFlow Microservices on localhost..."

DB_PATH="$(pwd)/data/users.db" uvicorn main:app --app-dir services/user-service --host 127.0.0.1 --port 8001 > logs/user-service.log 2>&1 &
echo $! > .pids/user.pid

DB_PATH="$(pwd)/data/products.db" uvicorn main:app --app-dir services/product-service --host 127.0.0.1 --port 8002 > logs/product-service.log 2>&1 &
echo $! > .pids/product.pid

DB_PATH="$(pwd)/data/inventory.db" uvicorn main:app --app-dir services/inventory-service --host 127.0.0.1 --port 8003 > logs/inventory-service.log 2>&1 &
echo $! > .pids/inventory.pid

DB_PATH="$(pwd)/data/orders.db" uvicorn main:app --app-dir services/order-service --host 127.0.0.1 --port 8004 > logs/order-service.log 2>&1 &
echo $! > .pids/order.pid

DB_PATH="$(pwd)/data/payments.db" uvicorn main:app --app-dir services/payment-service --host 127.0.0.1 --port 8005 > logs/payment-service.log 2>&1 &
echo $! > .pids/payment.pid

DB_PATH="$(pwd)/data/notifications.db" uvicorn main:app --app-dir services/notification-service --host 127.0.0.1 --port 8006 > logs/notification-service.log 2>&1 &
echo $! > .pids/notification.pid

uvicorn main:app --app-dir services/api-gateway --host 127.0.0.1 --port 8000 > logs/api-gateway.log 2>&1 &
echo $! > .pids/gateway.pid

echo "All 7 microservices launched!"
echo "Dashboard: http://localhost:8000"
echo "Cluster Health: http://localhost:8000/api/health"
echo "Run ./stop_local.sh to stop all services."
