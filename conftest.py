"""Shared pytest fixtures."""
import os
import tempfile
import pytest

# Set database path to temp file before importing app
_db_fd, _db_path = tempfile.mkstemp(suffix=".db")
os.environ["DATABASE_PATH"] = _db_path


@pytest.fixture(autouse=True)
def clean_db():
    """Reset the database before each test."""
    from database import init_db, get_db_connection

    # Drop and recreate tables
    conn = get_db_connection()
    conn.execute("DROP TABLE IF EXISTS orders")
    conn.execute("DROP TABLE IF EXISTS products")
    conn.execute("DROP TABLE IF EXISTS users")
    conn.commit()
    conn.close()

    init_db()
    yield

    # Clean up after test
    conn = get_db_connection()
    conn.execute("DROP TABLE IF EXISTS orders")
    conn.execute("DROP TABLE IF EXISTS products")
    conn.execute("DROP TABLE IF EXISTS users")
    conn.commit()
    conn.close()


@pytest.fixture
def client():
    """Create a test client.

    This fixture dynamically imports the Flask app, supporting both
    the monolithic app.py and refactored blueprint-based structures.
    """
    from app import app as flask_app
    flask_app.config["TESTING"] = True
    with flask_app.test_client() as c:
        yield c


@pytest.fixture
def sample_user(client):
    """Create and return a sample user."""
    resp = client.post("/users", json={
        "username": "jdoe",
        "email": "jdoe@example.com",
        "full_name": "John Doe",
    })
    return resp.get_json()


@pytest.fixture
def sample_product(client):
    """Create and return a sample product."""
    resp = client.post("/products", json={
        "name": "Widget",
        "description": "A fine widget",
        "price": 29.99,
        "stock": 100,
        "category": "gadgets",
    })
    return resp.get_json()


@pytest.fixture
def sample_order(client, sample_user, sample_product):
    """Create and return a sample order."""
    resp = client.post("/orders", json={
        "user_id": sample_user["id"],
        "product_id": sample_product["id"],
        "quantity": 2,
    })
    return resp.get_json()
