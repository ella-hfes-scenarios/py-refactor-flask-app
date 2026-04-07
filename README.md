# Flask App Refactoring Challenge

## Problem

You have a monolithic Flask application (`app.py`) that handles users, products, and orders for an online store. All routes, business logic, and database queries are crammed into a single file.

Your task is to **refactor** this application into a well-organized project structure using Flask Blueprints — without breaking any functionality.

## Current Structure

```
app.py          ← Everything is here (~400 lines)
database.py     ← Database setup (do not modify)
conftest.py     ← Test configuration (do not modify)
```

## Target Structure

```
app.py              ← Thin entry point: create app, register blueprints
database.py         ← Database setup (unchanged)
routes/
  __init__.py
  users.py          ← User endpoints as a Blueprint
  products.py       ← Product endpoints as a Blueprint
  orders.py         ← Order endpoints as a Blueprint
models/             ← (Optional) Extract DB query helpers
  __init__.py
  users.py
  products.py
  orders.py
```

## Requirements

1. **Use Flask Blueprints** — each resource (users, products, orders) must be a separate Blueprint
2. **Split route handlers** into `routes/users.py`, `routes/products.py`, `routes/orders.py`
3. **Keep `app.py` thin** — it should only create the Flask app and register blueprints (under 60 lines of code)
4. **Extract SQL queries** out of route handlers where possible (into models/ or helpers)
5. **All existing tests must pass** — do not change the API contract
6. **Do not modify** `database.py` or `conftest.py`

## Running Tests

```bash
pip install -r requirements.txt
pytest tests/visible/ -v
```

## API Endpoints

### Users
- `POST /users` — Create a user
- `GET /users` — List users (optional `?search=`)
- `GET /users/<id>` — Get user by ID
- `PUT /users/<id>` — Update user
- `DELETE /users/<id>` — Delete user

### Products
- `POST /products` — Create a product
- `GET /products` — List products (optional `?category=`, `?min_price=`, `?max_price=`, `?in_stock=`)
- `GET /products/<id>` — Get product by ID
- `PUT /products/<id>` — Update product
- `DELETE /products/<id>` — Delete product

### Orders
- `POST /orders` — Create an order (reduces stock)
- `GET /orders` — List orders (optional `?user_id=`, `?status=`)
- `GET /orders/<id>` — Get order by ID
- `PUT /orders/<id>/status` — Update order status (cancelling restores stock)
- `DELETE /orders/<id>` — Delete pending order (restores stock)

### Stats
- `GET /stats` — Store statistics (user count, product count, order count, revenue)

## Tips

- Start by creating the `routes/` directory and moving one resource at a time
- Use `flask.Blueprint("users", __name__)` pattern
- Import and register each blueprint in `app.py` with `app.register_blueprint()`
- Run tests frequently to catch regressions early
