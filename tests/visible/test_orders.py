"""Tests for order endpoints."""


class TestCreateOrder:
    def test_create_order_success(self, client, sample_user, sample_product):
        resp = client.post("/orders", json={
            "user_id": sample_user["id"],
            "product_id": sample_product["id"],
            "quantity": 3,
        })
        assert resp.status_code == 201
        data = resp.get_json()
        assert data["quantity"] == 3
        assert data["total_price"] == 3 * 29.99
        assert data["status"] == "pending"

    def test_create_order_missing_fields(self, client):
        resp = client.post("/orders", json={"user_id": 1})
        assert resp.status_code == 400

    def test_create_order_user_not_found(self, client, sample_product):
        resp = client.post("/orders", json={
            "user_id": 9999,
            "product_id": sample_product["id"],
            "quantity": 1,
        })
        assert resp.status_code == 404

    def test_create_order_insufficient_stock(self, client, sample_user, sample_product):
        resp = client.post("/orders", json={
            "user_id": sample_user["id"],
            "product_id": sample_product["id"],
            "quantity": 999,
        })
        assert resp.status_code == 400

    def test_create_order_reduces_stock(self, client, sample_user, sample_product):
        client.post("/orders", json={
            "user_id": sample_user["id"],
            "product_id": sample_product["id"],
            "quantity": 10,
        })
        resp = client.get(f"/products/{sample_product['id']}")
        assert resp.get_json()["stock"] == 90


class TestListOrders:
    def test_list_orders_empty(self, client):
        resp = client.get("/orders")
        assert resp.status_code == 200
        assert resp.get_json() == []

    def test_list_orders_filter_user(self, client, sample_order, sample_user):
        resp = client.get(f"/orders?user_id={sample_user['id']}")
        data = resp.get_json()
        assert len(data) == 1

    def test_list_orders_filter_status(self, client, sample_order):
        resp = client.get("/orders?status=pending")
        data = resp.get_json()
        assert len(data) == 1


class TestGetOrder:
    def test_get_order_success(self, client, sample_order):
        resp = client.get(f"/orders/{sample_order['id']}")
        assert resp.status_code == 200

    def test_get_order_not_found(self, client):
        resp = client.get("/orders/9999")
        assert resp.status_code == 404


class TestUpdateOrderStatus:
    def test_update_status_success(self, client, sample_order):
        resp = client.put(f"/orders/{sample_order['id']}/status", json={
            "status": "confirmed",
        })
        assert resp.status_code == 200
        assert resp.get_json()["status"] == "confirmed"

    def test_update_status_invalid(self, client, sample_order):
        resp = client.put(f"/orders/{sample_order['id']}/status", json={
            "status": "invalid_status",
        })
        assert resp.status_code == 400

    def test_cancel_order_restores_stock(self, client, sample_order, sample_product):
        client.put(f"/orders/{sample_order['id']}/status", json={
            "status": "cancelled",
        })
        resp = client.get(f"/products/{sample_product['id']}")
        assert resp.get_json()["stock"] == 100  # Restored


class TestDeleteOrder:
    def test_delete_pending_order(self, client, sample_order):
        resp = client.delete(f"/orders/{sample_order['id']}")
        assert resp.status_code == 200

    def test_delete_non_pending_order(self, client, sample_order):
        client.put(f"/orders/{sample_order['id']}/status", json={
            "status": "confirmed",
        })
        resp = client.delete(f"/orders/{sample_order['id']}")
        assert resp.status_code == 400

    def test_delete_order_restores_stock(self, client, sample_order, sample_product):
        client.delete(f"/orders/{sample_order['id']}")
        resp = client.get(f"/products/{sample_product['id']}")
        assert resp.get_json()["stock"] == 100


class TestStats:
    def test_stats_empty(self, client):
        resp = client.get("/stats")
        assert resp.status_code == 200
        data = resp.get_json()
        assert data["users"] == 0
        assert data["products"] == 0
        assert data["orders"] == 0
        assert data["total_revenue"] == 0

    def test_stats_with_data(self, client, sample_order):
        resp = client.get("/stats")
        data = resp.get_json()
        assert data["users"] == 1
        assert data["products"] == 1
        assert data["orders"] == 1
        assert data["total_revenue"] > 0
