import time
import httpx

GATEWAY = "http://127.0.0.1:8000"

def wait_for_cluster(timeout=15):
    start = time.time()
    while time.time() - start < timeout:
        try:
            r = httpx.get(f"{GATEWAY}/api/health", timeout=2.0)
            if r.status_code == 200 and r.json().get("cluster_status") == "healthy":
                return r.json()
        except Exception:
            pass
        time.sleep(0.5)
    raise RuntimeError("Cluster did not become healthy in time")

def main():
    health = wait_for_cluster()
    print("1. Cluster Health:", health["cluster_status"], "Services:", health["total_services"])
    assert health["total_services"] == 7, f"Expected 7 services, got {health['total_services']}"

    reg = httpx.post(f"{GATEWAY}/api/users/register", json={
        "name": "Amit Verma",
        "email": f"amit_{int(time.time())}@example.com",
        "password": "secret"
    })
    assert reg.status_code == 201, reg.text
    user_id = reg.json()["id"]
    print("2. Registered User ID:", user_id)

    products = httpx.get(f"{GATEWAY}/api/products").json()
    assert len(products) >= 5
    prod_id = products[0]["id"]
    inv_before = httpx.get(f"{GATEWAY}/api/inventory/{prod_id}").json()
    print(f"3. Product '{products[0]['name']}' initial stock:", inv_before["stock"])

    order_resp = httpx.post(f"{GATEWAY}/api/orders", json={
        "user_id": user_id,
        "product_id": prod_id,
        "quantity": 2,
        "payment_method": "UPI"
    })
    assert order_resp.status_code == 201, order_resp.text
    order = order_resp.json()
    assert order["status"] == "CONFIRMED"
    print("4. Order Confirmed:", order["id"], "Payment ID:", order["payment_id"])

    inv_after = httpx.get(f"{GATEWAY}/api/inventory/{prod_id}").json()
    assert inv_after["stock"] == inv_before["stock"] - 2
    print("5. Inventory updated stock:", inv_after["stock"])

    notifs = httpx.get(f"{GATEWAY}/api/notifications/user/{user_id}").json()
    assert len(notifs) >= 1
    print("6. Notification delivered:", notifs[0]["subject"])

    fail_resp = httpx.post(f"{GATEWAY}/api/orders", json={
        "user_id": user_id,
        "product_id": prod_id,
        "quantity": 1,
        "payment_method": "CARD",
        "simulate_payment_failure": True
    })
    assert fail_resp.status_code == 402
    inv_rollback = httpx.get(f"{GATEWAY}/api/inventory/{prod_id}").json()
    assert inv_rollback["stock"] == inv_after["stock"]
    print("7. Saga rollback verified: stock remained", inv_rollback["stock"])
    print("ALL E2E TESTS PASSED!")

if __name__ == "__main__":
    main()
