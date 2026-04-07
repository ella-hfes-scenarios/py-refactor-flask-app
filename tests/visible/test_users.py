"""Tests for user endpoints."""


class TestCreateUser:
    def test_create_user_success(self, client):
        resp = client.post("/users", json={
            "username": "alice",
            "email": "alice@example.com",
            "full_name": "Alice Smith",
        })
        assert resp.status_code == 201
        data = resp.get_json()
        assert data["username"] == "alice"
        assert data["email"] == "alice@example.com"
        assert "id" in data

    def test_create_user_missing_fields(self, client):
        resp = client.post("/users", json={"username": "alice"})
        assert resp.status_code == 400

    def test_create_user_invalid_email(self, client):
        resp = client.post("/users", json={
            "username": "alice",
            "email": "not-an-email",
            "full_name": "Alice",
        })
        assert resp.status_code == 400

    def test_create_user_duplicate_username(self, client, sample_user):
        resp = client.post("/users", json={
            "username": "jdoe",
            "email": "other@example.com",
            "full_name": "Jane Doe",
        })
        assert resp.status_code == 409


class TestListUsers:
    def test_list_users_empty(self, client):
        resp = client.get("/users")
        assert resp.status_code == 200
        assert resp.get_json() == []

    def test_list_users_with_data(self, client, sample_user):
        resp = client.get("/users")
        assert resp.status_code == 200
        data = resp.get_json()
        assert len(data) == 1

    def test_list_users_search(self, client, sample_user):
        resp = client.get("/users?search=jdoe")
        data = resp.get_json()
        assert len(data) == 1
        assert data[0]["username"] == "jdoe"


class TestGetUser:
    def test_get_user_success(self, client, sample_user):
        resp = client.get(f"/users/{sample_user['id']}")
        assert resp.status_code == 200
        assert resp.get_json()["username"] == "jdoe"

    def test_get_user_not_found(self, client):
        resp = client.get("/users/9999")
        assert resp.status_code == 404


class TestUpdateUser:
    def test_update_user_success(self, client, sample_user):
        resp = client.put(f"/users/{sample_user['id']}", json={
            "full_name": "John Updated",
        })
        assert resp.status_code == 200
        assert resp.get_json()["full_name"] == "John Updated"

    def test_update_user_not_found(self, client):
        resp = client.put("/users/9999", json={"full_name": "Nobody"})
        assert resp.status_code == 404


class TestDeleteUser:
    def test_delete_user_success(self, client, sample_user):
        resp = client.delete(f"/users/{sample_user['id']}")
        assert resp.status_code == 200

    def test_delete_user_not_found(self, client):
        resp = client.delete("/users/9999")
        assert resp.status_code == 404

    def test_delete_user_with_orders(self, client, sample_order, sample_user):
        resp = client.delete(f"/users/{sample_user['id']}")
        assert resp.status_code == 409
