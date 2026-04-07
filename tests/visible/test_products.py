"""Tests for product endpoints."""


class TestCreateProduct:
    def test_create_product_success(self, client):
        resp = client.post("/products", json={
            "name": "Gizmo",
            "price": 9.99,
            "stock": 50,
            "category": "gadgets",
        })
        assert resp.status_code == 201
        data = resp.get_json()
        assert data["name"] == "Gizmo"
        assert data["price"] == 9.99

    def test_create_product_missing_fields(self, client):
        resp = client.post("/products", json={"name": "Gizmo"})
        assert resp.status_code == 400

    def test_create_product_negative_price(self, client):
        resp = client.post("/products", json={
            "name": "Gizmo",
            "price": -5,
            "stock": 10,
        })
        assert resp.status_code == 400


class TestListProducts:
    def test_list_products_empty(self, client):
        resp = client.get("/products")
        assert resp.status_code == 200
        assert resp.get_json() == []

    def test_list_products_filter_category(self, client, sample_product):
        resp = client.get("/products?category=gadgets")
        data = resp.get_json()
        assert len(data) == 1

    def test_list_products_filter_price(self, client, sample_product):
        resp = client.get("/products?min_price=20&max_price=40")
        data = resp.get_json()
        assert len(data) == 1

    def test_list_products_in_stock(self, client, sample_product):
        resp = client.get("/products?in_stock=true")
        data = resp.get_json()
        assert len(data) == 1


class TestGetProduct:
    def test_get_product_success(self, client, sample_product):
        resp = client.get(f"/products/{sample_product['id']}")
        assert resp.status_code == 200

    def test_get_product_not_found(self, client):
        resp = client.get("/products/9999")
        assert resp.status_code == 404


class TestUpdateProduct:
    def test_update_product_success(self, client, sample_product):
        resp = client.put(f"/products/{sample_product['id']}", json={
            "price": 39.99,
        })
        assert resp.status_code == 200
        assert resp.get_json()["price"] == 39.99

    def test_update_product_not_found(self, client):
        resp = client.put("/products/9999", json={"price": 10})
        assert resp.status_code == 404


class TestDeleteProduct:
    def test_delete_product_success(self, client, sample_product):
        resp = client.delete(f"/products/{sample_product['id']}")
        assert resp.status_code == 200

    def test_delete_product_not_found(self, client):
        resp = client.delete("/products/9999")
        assert resp.status_code == 404

    def test_delete_product_with_orders(self, client, sample_order, sample_product):
        resp = client.delete(f"/products/{sample_product['id']}")
        assert resp.status_code == 409
