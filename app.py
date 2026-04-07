"""
Online Store API - Monolithic Flask Application

This application handles users, products, and orders for an online store.
All routes, business logic, and database queries are in this single file.

YOUR TASK: Refactor this application into a well-structured project:
  1. Create Flask Blueprints for each resource (users, products, orders)
  2. Extract route handlers into separate files under routes/
  3. Extract data access logic into model helpers under models/
  4. Keep all existing functionality working — all tests must pass

See README.md for full instructions.
"""
import sqlite3
from flask import Flask, request, jsonify
from database import get_db_connection, init_db


app = Flask(__name__)


@app.before_request
def before_request():
    """Ensure the database is initialized."""
    init_db()


# ============================================================
# USER ENDPOINTS
# ============================================================

@app.route("/users", methods=["POST"])
def create_user():
    """Create a new user."""
    data = request.get_json()
    if not data:
        return jsonify({"error": "Request body is required"}), 400

    username = data.get("username")
    email = data.get("email")
    full_name = data.get("full_name")

    if not username or not email or not full_name:
        return jsonify({"error": "username, email, and full_name are required"}), 400

    if "@" not in email:
        return jsonify({"error": "Invalid email format"}), 400

    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO users (username, email, full_name) VALUES (?, ?, ?)",
            (username, email, full_name),
        )
        conn.commit()
        user_id = cursor.lastrowid

        cursor.execute("SELECT * FROM users WHERE id = ?", (user_id,))
        user = cursor.fetchone()
        return jsonify({
            "id": user["id"],
            "username": user["username"],
            "email": user["email"],
            "full_name": user["full_name"],
            "created_at": user["created_at"],
        }), 201
    except sqlite3.IntegrityError as e:
        error_msg = str(e)
        if "username" in error_msg:
            return jsonify({"error": "Username already exists"}), 409
        elif "email" in error_msg:
            return jsonify({"error": "Email already exists"}), 409
        return jsonify({"error": "Integrity error"}), 409
    finally:
        conn.close()


@app.route("/users", methods=["GET"])
def list_users():
    """List all users with optional search."""
    search = request.args.get("search", "")
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        if search:
            cursor.execute(
                "SELECT * FROM users WHERE username LIKE ? OR email LIKE ? OR full_name LIKE ?",
                (f"%{search}%", f"%{search}%", f"%{search}%"),
            )
        else:
            cursor.execute("SELECT * FROM users ORDER BY id")
        users = cursor.fetchall()
        return jsonify([
            {
                "id": u["id"],
                "username": u["username"],
                "email": u["email"],
                "full_name": u["full_name"],
                "created_at": u["created_at"],
            }
            for u in users
        ])
    finally:
        conn.close()


@app.route("/users/<int:user_id>", methods=["GET"])
def get_user(user_id):
    """Get a single user by ID."""
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM users WHERE id = ?", (user_id,))
        user = cursor.fetchone()
        if not user:
            return jsonify({"error": "User not found"}), 404
        return jsonify({
            "id": user["id"],
            "username": user["username"],
            "email": user["email"],
            "full_name": user["full_name"],
            "created_at": user["created_at"],
        })
    finally:
        conn.close()


@app.route("/users/<int:user_id>", methods=["PUT"])
def update_user(user_id):
    """Update a user."""
    data = request.get_json()
    if not data:
        return jsonify({"error": "Request body is required"}), 400

    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM users WHERE id = ?", (user_id,))
        user = cursor.fetchone()
        if not user:
            return jsonify({"error": "User not found"}), 404

        username = data.get("username", user["username"])
        email = data.get("email", user["email"])
        full_name = data.get("full_name", user["full_name"])

        if "@" not in email:
            return jsonify({"error": "Invalid email format"}), 400

        cursor.execute(
            "UPDATE users SET username = ?, email = ?, full_name = ? WHERE id = ?",
            (username, email, full_name, user_id),
        )
        conn.commit()

        cursor.execute("SELECT * FROM users WHERE id = ?", (user_id,))
        updated = cursor.fetchone()
        return jsonify({
            "id": updated["id"],
            "username": updated["username"],
            "email": updated["email"],
            "full_name": updated["full_name"],
            "created_at": updated["created_at"],
        })
    except sqlite3.IntegrityError as e:
        error_msg = str(e)
        if "username" in error_msg:
            return jsonify({"error": "Username already exists"}), 409
        elif "email" in error_msg:
            return jsonify({"error": "Email already exists"}), 409
        return jsonify({"error": "Integrity error"}), 409
    finally:
        conn.close()


@app.route("/users/<int:user_id>", methods=["DELETE"])
def delete_user(user_id):
    """Delete a user."""
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM users WHERE id = ?", (user_id,))
        user = cursor.fetchone()
        if not user:
            return jsonify({"error": "User not found"}), 404

        # Check for existing orders
        cursor.execute("SELECT COUNT(*) as count FROM orders WHERE user_id = ?", (user_id,))
        order_count = cursor.fetchone()["count"]
        if order_count > 0:
            return jsonify({"error": "Cannot delete user with existing orders"}), 409

        cursor.execute("DELETE FROM users WHERE id = ?", (user_id,))
        conn.commit()
        return jsonify({"message": "User deleted successfully"})
    finally:
        conn.close()


# ============================================================
# PRODUCT ENDPOINTS
# ============================================================

@app.route("/products", methods=["POST"])
def create_product():
    """Create a new product."""
    data = request.get_json()
    if not data:
        return jsonify({"error": "Request body is required"}), 400

    name = data.get("name")
    description = data.get("description", "")
    price = data.get("price")
    stock = data.get("stock", 0)
    category = data.get("category")

    if not name or price is None:
        return jsonify({"error": "name and price are required"}), 400

    if not isinstance(price, (int, float)) or price < 0:
        return jsonify({"error": "price must be a non-negative number"}), 400

    if not isinstance(stock, int) or stock < 0:
        return jsonify({"error": "stock must be a non-negative integer"}), 400

    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO products (name, description, price, stock, category) VALUES (?, ?, ?, ?, ?)",
            (name, description, price, stock, category),
        )
        conn.commit()
        product_id = cursor.lastrowid

        cursor.execute("SELECT * FROM products WHERE id = ?", (product_id,))
        product = cursor.fetchone()
        return jsonify({
            "id": product["id"],
            "name": product["name"],
            "description": product["description"],
            "price": product["price"],
            "stock": product["stock"],
            "category": product["category"],
            "created_at": product["created_at"],
        }), 201
    finally:
        conn.close()


@app.route("/products", methods=["GET"])
def list_products():
    """List products with optional filtering."""
    category = request.args.get("category")
    min_price = request.args.get("min_price", type=float)
    max_price = request.args.get("max_price", type=float)
    in_stock = request.args.get("in_stock")

    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        query = "SELECT * FROM products WHERE 1=1"
        params = []

        if category:
            query += " AND category = ?"
            params.append(category)

        if min_price is not None:
            query += " AND price >= ?"
            params.append(min_price)

        if max_price is not None:
            query += " AND price <= ?"
            params.append(max_price)

        if in_stock == "true":
            query += " AND stock > 0"

        query += " ORDER BY id"
        cursor.execute(query, params)
        products = cursor.fetchall()

        return jsonify([
            {
                "id": p["id"],
                "name": p["name"],
                "description": p["description"],
                "price": p["price"],
                "stock": p["stock"],
                "category": p["category"],
                "created_at": p["created_at"],
            }
            for p in products
        ])
    finally:
        conn.close()


@app.route("/products/<int:product_id>", methods=["GET"])
def get_product(product_id):
    """Get a single product by ID."""
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM products WHERE id = ?", (product_id,))
        product = cursor.fetchone()
        if not product:
            return jsonify({"error": "Product not found"}), 404
        return jsonify({
            "id": product["id"],
            "name": product["name"],
            "description": product["description"],
            "price": product["price"],
            "stock": product["stock"],
            "category": product["category"],
            "created_at": product["created_at"],
        })
    finally:
        conn.close()


@app.route("/products/<int:product_id>", methods=["PUT"])
def update_product(product_id):
    """Update a product."""
    data = request.get_json()
    if not data:
        return jsonify({"error": "Request body is required"}), 400

    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM products WHERE id = ?", (product_id,))
        product = cursor.fetchone()
        if not product:
            return jsonify({"error": "Product not found"}), 404

        name = data.get("name", product["name"])
        description = data.get("description", product["description"])
        price = data.get("price", product["price"])
        stock = data.get("stock", product["stock"])
        category = data.get("category", product["category"])

        if not isinstance(price, (int, float)) or price < 0:
            return jsonify({"error": "price must be a non-negative number"}), 400

        if not isinstance(stock, int) or stock < 0:
            return jsonify({"error": "stock must be a non-negative integer"}), 400

        cursor.execute(
            "UPDATE products SET name = ?, description = ?, price = ?, stock = ?, category = ? WHERE id = ?",
            (name, description, price, stock, category, product_id),
        )
        conn.commit()

        cursor.execute("SELECT * FROM products WHERE id = ?", (product_id,))
        updated = cursor.fetchone()
        return jsonify({
            "id": updated["id"],
            "name": updated["name"],
            "description": updated["description"],
            "price": updated["price"],
            "stock": updated["stock"],
            "category": updated["category"],
            "created_at": updated["created_at"],
        })
    finally:
        conn.close()


@app.route("/products/<int:product_id>", methods=["DELETE"])
def delete_product(product_id):
    """Delete a product."""
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM products WHERE id = ?", (product_id,))
        product = cursor.fetchone()
        if not product:
            return jsonify({"error": "Product not found"}), 404

        # Check for existing orders
        cursor.execute("SELECT COUNT(*) as count FROM orders WHERE product_id = ?", (product_id,))
        order_count = cursor.fetchone()["count"]
        if order_count > 0:
            return jsonify({"error": "Cannot delete product with existing orders"}), 409

        cursor.execute("DELETE FROM products WHERE id = ?", (product_id,))
        conn.commit()
        return jsonify({"message": "Product deleted successfully"})
    finally:
        conn.close()


# ============================================================
# ORDER ENDPOINTS
# ============================================================

@app.route("/orders", methods=["POST"])
def create_order():
    """Create a new order."""
    data = request.get_json()
    if not data:
        return jsonify({"error": "Request body is required"}), 400

    user_id = data.get("user_id")
    product_id = data.get("product_id")
    quantity = data.get("quantity")

    if not user_id or not product_id or not quantity:
        return jsonify({"error": "user_id, product_id, and quantity are required"}), 400

    if not isinstance(quantity, int) or quantity <= 0:
        return jsonify({"error": "quantity must be a positive integer"}), 400

    conn = get_db_connection()
    try:
        cursor = conn.cursor()

        # Verify user exists
        cursor.execute("SELECT * FROM users WHERE id = ?", (user_id,))
        user = cursor.fetchone()
        if not user:
            return jsonify({"error": "User not found"}), 404

        # Verify product exists and has stock
        cursor.execute("SELECT * FROM products WHERE id = ?", (product_id,))
        product = cursor.fetchone()
        if not product:
            return jsonify({"error": "Product not found"}), 404

        if product["stock"] < quantity:
            return jsonify({
                "error": f"Insufficient stock. Available: {product['stock']}, Requested: {quantity}"
            }), 400

        total_price = product["price"] * quantity

        # Update stock
        cursor.execute(
            "UPDATE products SET stock = stock - ? WHERE id = ?",
            (quantity, product_id),
        )

        # Create order
        cursor.execute(
            "INSERT INTO orders (user_id, product_id, quantity, total_price, status) VALUES (?, ?, ?, ?, ?)",
            (user_id, product_id, quantity, total_price, "pending"),
        )
        conn.commit()
        order_id = cursor.lastrowid

        cursor.execute("SELECT * FROM orders WHERE id = ?", (order_id,))
        order = cursor.fetchone()
        return jsonify({
            "id": order["id"],
            "user_id": order["user_id"],
            "product_id": order["product_id"],
            "quantity": order["quantity"],
            "total_price": order["total_price"],
            "status": order["status"],
            "created_at": order["created_at"],
        }), 201
    finally:
        conn.close()


@app.route("/orders", methods=["GET"])
def list_orders():
    """List orders with optional filtering."""
    user_id = request.args.get("user_id", type=int)
    status = request.args.get("status")

    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        query = "SELECT * FROM orders WHERE 1=1"
        params = []

        if user_id:
            query += " AND user_id = ?"
            params.append(user_id)

        if status:
            query += " AND status = ?"
            params.append(status)

        query += " ORDER BY id"
        cursor.execute(query, params)
        orders = cursor.fetchall()

        return jsonify([
            {
                "id": o["id"],
                "user_id": o["user_id"],
                "product_id": o["product_id"],
                "quantity": o["quantity"],
                "total_price": o["total_price"],
                "status": o["status"],
                "created_at": o["created_at"],
            }
            for o in orders
        ])
    finally:
        conn.close()


@app.route("/orders/<int:order_id>", methods=["GET"])
def get_order(order_id):
    """Get a single order by ID."""
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM orders WHERE id = ?", (order_id,))
        order = cursor.fetchone()
        if not order:
            return jsonify({"error": "Order not found"}), 404
        return jsonify({
            "id": order["id"],
            "user_id": order["user_id"],
            "product_id": order["product_id"],
            "quantity": order["quantity"],
            "total_price": order["total_price"],
            "status": order["status"],
            "created_at": order["created_at"],
        })
    finally:
        conn.close()


@app.route("/orders/<int:order_id>/status", methods=["PUT"])
def update_order_status(order_id):
    """Update order status."""
    data = request.get_json()
    if not data:
        return jsonify({"error": "Request body is required"}), 400

    new_status = data.get("status")
    valid_statuses = ["pending", "confirmed", "shipped", "delivered", "cancelled"]

    if not new_status or new_status not in valid_statuses:
        return jsonify({
            "error": f"status must be one of: {', '.join(valid_statuses)}"
        }), 400

    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM orders WHERE id = ?", (order_id,))
        order = cursor.fetchone()
        if not order:
            return jsonify({"error": "Order not found"}), 404

        # If cancelling, restore stock
        if new_status == "cancelled" and order["status"] != "cancelled":
            cursor.execute(
                "UPDATE products SET stock = stock + ? WHERE id = ?",
                (order["quantity"], order["product_id"]),
            )

        cursor.execute(
            "UPDATE orders SET status = ? WHERE id = ?",
            (new_status, order_id),
        )
        conn.commit()

        cursor.execute("SELECT * FROM orders WHERE id = ?", (order_id,))
        updated = cursor.fetchone()
        return jsonify({
            "id": updated["id"],
            "user_id": updated["user_id"],
            "product_id": updated["product_id"],
            "quantity": updated["quantity"],
            "total_price": updated["total_price"],
            "status": updated["status"],
            "created_at": updated["created_at"],
        })
    finally:
        conn.close()


@app.route("/orders/<int:order_id>", methods=["DELETE"])
def delete_order(order_id):
    """Delete an order (only if pending)."""
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM orders WHERE id = ?", (order_id,))
        order = cursor.fetchone()
        if not order:
            return jsonify({"error": "Order not found"}), 404

        if order["status"] != "pending":
            return jsonify({"error": "Only pending orders can be deleted"}), 400

        # Restore stock
        cursor.execute(
            "UPDATE products SET stock = stock + ? WHERE id = ?",
            (order["quantity"], order["product_id"]),
        )

        cursor.execute("DELETE FROM orders WHERE id = ?", (order_id,))
        conn.commit()
        return jsonify({"message": "Order deleted successfully"})
    finally:
        conn.close()


# ============================================================
# STATISTICS ENDPOINT
# ============================================================

@app.route("/stats", methods=["GET"])
def get_stats():
    """Get store statistics."""
    conn = get_db_connection()
    try:
        cursor = conn.cursor()

        cursor.execute("SELECT COUNT(*) as count FROM users")
        user_count = cursor.fetchone()["count"]

        cursor.execute("SELECT COUNT(*) as count FROM products")
        product_count = cursor.fetchone()["count"]

        cursor.execute("SELECT COUNT(*) as count FROM orders")
        order_count = cursor.fetchone()["count"]

        cursor.execute("SELECT COALESCE(SUM(total_price), 0) as revenue FROM orders WHERE status != 'cancelled'")
        total_revenue = cursor.fetchone()["revenue"]

        return jsonify({
            "users": user_count,
            "products": product_count,
            "orders": order_count,
            "total_revenue": total_revenue,
        })
    finally:
        conn.close()


if __name__ == "__main__":
    init_db()
    app.run(debug=True, port=5000)
