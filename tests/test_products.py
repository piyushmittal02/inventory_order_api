import pytest

from app import app
from extensions import db
from models.product import Product
from decimal import Decimal

@pytest.fixture

def client():
    app.config["TESTING"] = True

    with app.app_context():
        db.create_all()

        test_product = Product(
            name="Test Keyboard",
            price=1500,
            stock=10
        )

        db.session.add(test_product)
        db.session.commit()

        with app.test_client() as client:
            yield client

        db.session.remove()
        db.drop_all()


def test_get_products_returns_200(client):
    response = client.get("/products")

    assert response.status_code == 200

    data = response.get_json()

    assert "products" in data
    assert isinstance(data["products"], list)
    
def test_get_missing_product_returns_404(client):
    response = client.get("/products/999999")

    assert response.status_code == 404
    
def test_get_existing_product_returns_200(client):
    response = client.get("/products/1")

    assert response.status_code == 200

    data = response.get_json()

    assert "product" in data
    assert data["product"]["id"] == 1

def test_get_existing_product_contains_expected_fields(client):
    response = client.get("/products/1")

    assert response.status_code == 200

    data = response.get_json()
    product = data["product"]

    assert "id" in product
    assert "name" in product
    assert "price" in product
    assert "stock" in product
    
def test_create_product_without_token_returns_401(client):
    response = client.post(
        "/products",
        json={
            "name": "Unauthorized Product",
            "price": 100,
            "stock": 5
        }
    )

    assert response.status_code == 401
    
# def test_create_product_with_customer_token_returns_403(client):
#     response = client.post(
#         "/products",
#         headers={
#             "Authorization": "Bearer invalid_customer_token"
#         },
#         json={
#             "name": "Unauthorized Product",
#             "price": 100,
#             "stock": 5
#         }
#     )

#     assert response.status_code == 403
def test_create_product_with_invalid_token_returns_401(client):
    response = client.post(
        "/products",
        headers={
            "Authorization": "Bearer invalid_token"
        },
        json={
            "name": "Invalid Token Product",
            "price": 100,
            "stock": 5
        }
    )

    assert response.status_code == 401
    
def test_update_product_without_token_returns_401(client):
    response = client.patch(
        "/products/1",
        json={
            "stock": 20
        }
    )

    assert response.status_code == 401
    
def test_delete_product_without_token_returns_401(client):
    response = client.delete("/products/1")

    assert response.status_code == 401
    
def test_update_product_with_invalid_token_returns_401(client):
    response = client.patch(
        "/products/1",
        headers={
            "Authorization": "Bearer invalid_token"
        },
        json={
            "stock": 20
        }
    )

    assert response.status_code == 401
    
def test_delete_product_with_invalid_token_returns_401(client):
    response = client.delete(
        "/products/1",
        headers={
            "Authorization": "Bearer invalid_token"
        }
    )

    assert response.status_code == 401

    
def test_products_uses_test_database(client):
    response = client.get("/products")

    assert response.status_code == 200

    data = response.get_json()
    products = data["products"]

    assert len(products) == 1
    assert products[0]["name"] == "Test Keyboard"
    
    
def test_customer_token_cannot_create_product_returns_403(client):
    # Register a customer
    client.post(
        "/register",
        json={
            "username": "pytest_customer_auth",
            "password": "TestPassword123!"
        }
    )

    # Log in to obtain a real JWT
    login_response = client.post(
        "/login",
        json={
            "username": "pytest_customer_auth",
            "password": "TestPassword123!"
        }
    )

    assert login_response.status_code == 200

    token = login_response.get_json()["token"]

    # Try creating a product as a customer
    response = client.post(
        "/products",
        headers={
            "Authorization": f"Bearer {token}"
        },
        json={
            "name": "Customer Test Product",
            "price": 100,
            "stock": 5
        }
    )

    assert response.status_code == 403
    
def test_customer_token_cannot_update_product_returns_403(client):
    # Register a customer
    client.post(
        "/register",
        json={
            "username": "pytest_customer_update",
            "password": "TestPassword123!"
        }
    )

    # Log in to obtain a valid JWT
    login_response = client.post(
        "/login",
        json={
            "username": "pytest_customer_update",
            "password": "TestPassword123!"
        }
    )

    assert login_response.status_code == 200

    token = login_response.get_json()["token"]

    # Try updating a product as a customer
    response = client.patch(
        "/products/1",
        headers={
            "Authorization": f"Bearer {token}"
        },
        json={
            "stock": 20
        }
    )

    assert response.status_code == 403
    
def test_customer_token_cannot_delete_product_returns_403(client):
    # Register a customer
    register_response = client.post(
        "/register",
        json={
            "username": "pytest_customer_delete",
            "password": "TestPassword123!"
        }
    )

    assert register_response.status_code == 201

    # Log in to obtain a valid JWT
    login_response = client.post(
        "/login",
        json={
            "username": "pytest_customer_delete",
            "password": "TestPassword123!"
        }
    )

    assert login_response.status_code == 200

    token = login_response.get_json()["token"]

    # Try deleting a product as a customer
    response = client.delete(
        "/products/1",
        headers={
            "Authorization": f"Bearer {token}"
        }
    )

    assert response.status_code == 403

def test_get_products_pagination(client):

    db.session.add_all([
        Product(name="Test Mouse", price=500, stock=20),
        Product(name="Test Monitor", price=5000, stock=5)
    ])

    db.session.commit()

    # First page
    response = client.get("/products?page=1&per_page=2")

    assert response.status_code == 200

    data = response.get_json()

    assert data["page"] == 1
    assert data["per_page"] == 2
    assert data["total"] == 3
    assert data["total_pages"] == 2
    assert data["has_next"] is True
    assert data["has_prev"] is False
    assert len(data["products"]) == 2

    # Second page
    response = client.get("/products?page=2&per_page=2")

    data = response.get_json()

    assert data["page"] == 2
    assert data["has_prev"] is True
    assert data["has_next"] is False
    assert len(data["products"]) == 1
    
def test_get_products_search_and_price_filter(client):

    db.session.add_all([
        Product(name="Mechanical Keyboard", price=1800, stock=10),
        Product(name="Wireless Mouse", price=900, stock=15)
    ])

    db.session.commit()

    response = client.get(
        "/products?search=keyboard&min_price=1000&max_price=2000"
    )

    assert response.status_code == 200

    data = response.get_json()

    assert data["total"] == 2

    for product in data["products"]:
      assert "keyboard" in product["name"].lower()

      price = Decimal(str(product["price"]))

      assert Decimal("1000") <= price <= Decimal("2000")
        
def test_get_products_sort_by_price_desc(client):

    response = client.get(
        "/products?sort_by=price&sort_order=desc"
    )

    assert response.status_code == 200

    products = response.get_json()["products"]

    prices = [product["price"] for product in products]

    assert prices == sorted(prices, reverse=True)

def test_get_products_invalid_parameters(client):

    invalid_queries = [
        "?page=0",
        "?page=abc",
        "?per_page=101",
        "?min_price=invalid",
        "?min_price=2000&max_price=1000",
        "?sort_by=unknown",
        "?sort_order=invalid"
    ]

    for query in invalid_queries:

        response = client.get(f"/products{query}")

        assert response.status_code == 400