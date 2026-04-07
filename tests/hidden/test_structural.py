"""Hidden structural tests — verify the refactoring was done properly."""
import os
import ast
import importlib


PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


class TestBlueprintStructure:
    """Verify that Flask Blueprints are used."""

    def test_routes_directory_exists(self):
        routes_dir = os.path.join(PROJECT_ROOT, "routes")
        assert os.path.isdir(routes_dir), (
            "Expected a 'routes/' directory for blueprint modules"
        )

    def test_users_route_file_exists(self):
        path = os.path.join(PROJECT_ROOT, "routes", "users.py")
        assert os.path.isfile(path), "Expected routes/users.py"

    def test_products_route_file_exists(self):
        path = os.path.join(PROJECT_ROOT, "routes", "products.py")
        assert os.path.isfile(path), "Expected routes/products.py"

    def test_orders_route_file_exists(self):
        path = os.path.join(PROJECT_ROOT, "routes", "orders.py")
        assert os.path.isfile(path), "Expected routes/orders.py"

    def test_blueprints_are_registered(self):
        """Verify the app registers at least 3 blueprints."""
        from app import app
        blueprint_names = list(app.blueprints.keys())
        assert len(blueprint_names) >= 3, (
            f"Expected at least 3 blueprints, found: {blueprint_names}"
        )

    def test_blueprint_names_match_resources(self):
        """Verify blueprint names correspond to resource types."""
        from app import app
        names = set(app.blueprints.keys())
        expected = {"users", "products", "orders"}
        assert expected.issubset(names), (
            f"Expected blueprints {expected}, found {names}"
        )


class TestCodeOrganization:
    """Verify proper separation of concerns."""

    def test_app_py_is_small(self):
        """app.py should be a thin entry point after refactoring."""
        app_path = os.path.join(PROJECT_ROOT, "app.py")
        with open(app_path) as f:
            lines = f.readlines()
        # Filter out blank lines and comments
        code_lines = [
            l for l in lines
            if l.strip() and not l.strip().startswith("#")
        ]
        assert len(code_lines) <= 60, (
            f"app.py has {len(code_lines)} code lines — expected <= 60 after refactoring. "
            "Move route handlers into blueprint modules."
        )

    def test_no_inline_sql_in_routes(self):
        """Route files should not contain raw SQL strings (use model helpers)."""
        routes_dir = os.path.join(PROJECT_ROOT, "routes")
        if not os.path.isdir(routes_dir):
            return  # Skip if routes/ doesn't exist yet

        sql_keywords = ["SELECT ", "INSERT ", "UPDATE ", "DELETE ", "CREATE TABLE"]
        for fname in os.listdir(routes_dir):
            if not fname.endswith(".py"):
                continue
            filepath = os.path.join(routes_dir, fname)
            with open(filepath) as f:
                content = f.read()
            for kw in sql_keywords:
                assert kw not in content.upper() or "import" in content.lower(), (
                    f"Found raw SQL '{kw}' in routes/{fname}. "
                    "Extract database queries into model/helper modules."
                )

    def test_route_files_use_blueprints(self):
        """Each route file should define a Blueprint."""
        routes_dir = os.path.join(PROJECT_ROOT, "routes")
        if not os.path.isdir(routes_dir):
            return

        for fname in ["users.py", "products.py", "orders.py"]:
            filepath = os.path.join(routes_dir, fname)
            if not os.path.isfile(filepath):
                continue
            with open(filepath) as f:
                content = f.read()
            assert "Blueprint" in content, (
                f"routes/{fname} should use Flask Blueprint"
            )


class TestFunctionalityPreserved:
    """Re-run core functional tests to ensure refactoring didn't break anything."""

    def test_full_user_lifecycle(self, client):
        # Create
        resp = client.post("/users", json={
            "username": "lifecycle",
            "email": "life@cycle.com",
            "full_name": "Life Cycle",
        })
        assert resp.status_code == 201
        user_id = resp.get_json()["id"]

        # Read
        resp = client.get(f"/users/{user_id}")
        assert resp.status_code == 200

        # Update
        resp = client.put(f"/users/{user_id}", json={"full_name": "Updated"})
        assert resp.status_code == 200
        assert resp.get_json()["full_name"] == "Updated"

        # Delete
        resp = client.delete(f"/users/{user_id}")
        assert resp.status_code == 200

        # Verify gone
        resp = client.get(f"/users/{user_id}")
        assert resp.status_code == 404

    def test_full_order_workflow(self, client):
        # Setup
        user = client.post("/users", json={
            "username": "buyer",
            "email": "buyer@shop.com",
            "full_name": "The Buyer",
        }).get_json()

        product = client.post("/products", json={
            "name": "Test Item",
            "price": 50.0,
            "stock": 20,
            "category": "test",
        }).get_json()

        # Create order
        order = client.post("/orders", json={
            "user_id": user["id"],
            "product_id": product["id"],
            "quantity": 5,
        }).get_json()
        assert order["total_price"] == 250.0

        # Check stock decreased
        p = client.get(f"/products/{product['id']}").get_json()
        assert p["stock"] == 15

        # Update status
        resp = client.put(f"/orders/{order['id']}/status", json={"status": "confirmed"})
        assert resp.status_code == 200

        # Cancel — stock should restore
        resp = client.put(f"/orders/{order['id']}/status", json={"status": "cancelled"})
        assert resp.status_code == 200
        p = client.get(f"/products/{product['id']}").get_json()
        assert p["stock"] == 20

    def test_stats_endpoint(self, client):
        resp = client.get("/stats")
        assert resp.status_code == 200
        data = resp.get_json()
        assert "users" in data
        assert "products" in data
        assert "orders" in data
        assert "total_revenue" in data
