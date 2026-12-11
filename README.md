# Inventory and Order Management API

A RESTful backend API built with Flask and SQLAlchemy for managing products, inventory, user authentication, and customer orders.

The project demonstrates backend development concepts including REST APIs, JWT authentication, role-based access control, database operations, inventory management, Redis-backed rate limiting, and automated testing with Pytest.

## Features

* **User Authentication:** Register users and log in using username and password.
* **JWT Authentication:** Protect API endpoints using JSON Web Tokens.
* **Product Management:** Retrieve, create, update, and delete products.
* **Inventory Management:** Track product stock and update inventory when orders are placed or cancelled.
* **Order Management:** Create orders, retrieve order information, and manage order status.
* **Authorization:** Restrict product-management operations and enforce order ownership checks.
* **Rate Limiting:** Protect login and order-creation endpoints using a Redis-backed Token Bucket algorithm.
* **Atomic Rate Limiting:** Execute token-bucket updates using Redis Lua scripts to handle concurrent requests safely.
* **Failure Handling:** Return appropriate HTTP responses when rate limits are exceeded or Redis becomes unavailable.
* **Database Migrations:** Manage database schema changes using Flask-Migrate and Alembic.
* **Automated Testing:** Test API endpoints, authentication, input validation, order processing, inventory behavior, and Redis rate-limiter functionality using Pytest.

## Technology Stack

* Python
* Flask
* Flask-SQLAlchemy
* SQLAlchemy
* Flask-Migrate
* Alembic
* PyJWT
* Redis
* redis-py
* Redis Lua scripting
* Pytest
* SQLite for local development by default
* Docker for running Redis locally

## Project Structure

```text
inventory_order_api/
├── app.py
├── config.py
├── extensions.py
├── requirements.txt
├── .gitignore
├── migrations/
│   └── versions/
├── models/
│   ├── user.py
│   ├── product.py
│   ├── order.py
│   └── orderitem.py
├── repositories/
│   ├── user_repository.py
│   ├── product_repository.py
│   └── order_repository.py
├── routes/
│   ├── auth_routes.py
│   ├── product_routes.py
│   └── order_routes.py
├── services/
│   ├── __init__.py
│   ├── product_service.py
│   └── order_service.py
├── rate_limiting/
│   ├── __init__.py
│   ├── redis_client.py
│   ├── limiter.py
│   ├── policies.py
│   ├── token_bucket.py
│   └── token_bucket.lua
└── tests/
    ├── conftest.py
    ├── test_auth.py
    ├── test_products.py
    ├── test_orders.py
    └── test_rate_limiter_redis.py
```

## Architecture Overview

* **Routes:** Handle incoming HTTP requests and return API responses.
* **Services:** Implement business logic, including product and order operations.
* **Repositories:** Encapsulate database-access operations.
* **Models:** Define database entities and their relationships.
* **Rate Limiting:** Enforce request limits using Redis and the Token Bucket algorithm.
* **Redis Lua Script:** Perform token-bucket operations atomically.
* **Migrations:** Track database schema changes.
* **Tests:** Verify expected API behavior and help prevent regressions.

## Getting Started

### 1. Clone the repository

```bash
git clone https://github.com/piyushmittal02/inventory_order_api.git
cd inventory_order_api
```

### 2. Create a virtual environment

On Windows PowerShell:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

### 3. Install dependencies

```powershell
python -m pip install -r requirements.txt
```

### 4. Configure the environment

Create a local `.env` file in the project root.

Example:

```env
JWT_SECRET_KEY=your_secure_secret_key
DATABASE_URL=sqlite:///app.db
REDIS_URL=redis://127.0.0.1:6380/0
RATE_LIMIT_ENABLED=true
```

The application uses SQLite by default when `DATABASE_URL` is not set.

Keep secret keys and other sensitive configuration out of version control. The `.env` file should remain excluded by `.gitignore`.

### 5. Start Redis

The rate limiter requires a running Redis server.

Docker can be used to run Redis locally.

Create the Redis container:

```powershell
docker