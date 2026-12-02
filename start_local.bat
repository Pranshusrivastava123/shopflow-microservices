@echo off
mkdir data 2>nul
mkdir logs 2>nul
set "DB_PATH=%cd%\data\users.db"
start "user-service (8001)" py -m uvicorn main:app --app-dir services\user-service --host 127.0.0.1 --port 8001
set "DB_PATH=%cd%\data\products.db"
start "product-service (8002)" py -m uvicorn main:app --app-dir services\product-service --host 127.0.0.1 --port 8002
set "DB_PATH=%cd%\data\inventory.db"
start "inventory-service (8003)" py -m uvicorn main:app --app-dir services\inventory-service --host 127.0.0.1 --port 8003
set "DB_PATH=%cd%\data\orders.db"
start "order-service (8004)" py -m uvicorn main:app --app-dir services\order-service --host 127.0.0.1 --port 8004
set "DB_PATH=%cd%\data\payments.db"
start "payment-service (8005)" py -m uvicorn main:app --app-dir services\payment-service --host 127.0.0.1 --port 8005
set "DB_PATH=%cd%\data\notifications.db"
start "notification-service (8006)" py -m uvicorn main:app --app-dir services\notification-service --host 127.0.0.1 --port 8006
start "api-gateway (8000)" py -m uvicorn main:app --app-dir services\api-gateway --host 127.0.0.1 --port 8000
echo All 7 microservices started! Open http://localhost:8000 in your browser.