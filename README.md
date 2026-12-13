# Inventory and Order Management API

A RESTful backend API built with Flask and SQLAlchemy for managing products, inventory, user authentication, and customer orders.

The project demonstrates practical backend engineering concepts including REST API design, JWT authentication, role-based access control, database transactions, inventory consistency, Redis-backed rate limiting, and automated testing.

## Features

- **User Authentication:** Register users and authenticate using username and password.
- **JWT Authentication:** Protect API endpoints using JSON Web Tokens.
- **Product Management:** Retrieve, create, update, and delete products.
- **Inventory Management:** Track product stock and update inventory when orders are placed or cancelled.
- **Atomic Inventory Updates:** Use conditional database updates to prevent orders from consuming unavailable stock.
- **Order Management:** Create orders, retrieve order information, and manage order status.
- **Authorization:** Restrict product-management operations and enforce order ownership checks.
- **Redis Rate Limiting:** Protect registration, login, and order-creation endpoints using the Token Bucket algorithm.
- **Atomic Rate Limiting:** Execute token-bucket updates using Redis Lua scripts.
- **Failure Handling:** Return appropriate HTTP responses when rate limits are exceeded or Redis becomes unavailable.
- **Database Migrations:** Manage database schema changes using Flask-Migrate and Alembic.
- **Automated Testing:** Test authentication, API functionality, inventory consistency, and Redis rate limiting using Pytest.

## Technology Stack

- Python
- Flask
- Flask-SQLAlchemy
- SQLAlchemy
- Flask-Migrate
- Alembic
- PyJWT
- Redis
- redis-py
- Redis Lua scripting
- Pytest
- SQLite for local development
- Docker for running Redis locally

## Project Structure

```text
inventory_order_api/
├── app.py
├── config.py
├── extensions.py
├── errors.py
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

The application follows a layered architecture.

- **Routes:** Handle incoming HTTP requests, authentication checks, validation, and API responses.
- **Services:** Implement business logic for product and order operations.
- **Repositories:** Encapsulate database-access operations.
- **Models:** Define database entities and relationships.
- **Rate Limiting:** Enforce request limits using Redis and the Token Bucket algorithm.
- **Redis Lua Script:** Perform token-bucket operations atomically.
- **Migrations:** Track database schema changes.
- **Tests:** Verify application behavior and prevent regressions.

### Order Creation Flow

```text
Client Request
      |
      v
POST /orders
      |
      v
JWT Authentication
      |
      v
User Identification
      |
      v
Redis Rate Limiter
      |
      v
Request Validation
      |
      v
Product Lookup
      |
      v
Initial Stock Check
      |
      v
Calculate Order Total
      |
      v
Atomic Stock Deduction
      |
      v
Create Order and Order Items
      |
      v
Database Commit
      |
      v
201 Created
```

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

### 4. Configure environment variables

Create a `.env` file in the project root.

Example:

```env
JWT_SECRET_KEY=replace_with_a_secure_secret_at_least_32_characters
DATABASE_URL=sqlite:///app.db
REDIS_URL=redis://127.0.0.1:6380/0
RATE_LIMIT_ENABLED=true
```

Generate a secure JWT secret using:

```powershell
python -c "import secrets; print(secrets.token_urlsafe(32))"
```

The application uses SQLite by default when `DATABASE_URL` is not configured.

Rate limiting is enabled by default.

Keep actual secrets and environment-specific configuration out of version control. The `.env` file should remain excluded by `.gitignore`.

### 5. Start Redis

The rate limiter requires a running Redis server.

Run Redis using Docker:

```powershell
docker run -d `
  --name inventory-rate-limiter-redis `
  -p 6380:6379 `
  --restart unless-stopped `
  redis:7-alpine
```

If the container already exists but is stopped:

```powershell
docker start inventory-rate-limiter-redis
```

Verify the Redis connection:

```powershell
docker exec inventory-rate-limiter-redis redis-cli ping
```

Expected response:

```text
PONG
```

The application connects using:

```text
redis://127.0.0.1:6380/0
```

### 6. Apply database migrations

Run:

```powershell
flask --app app db upgrade
```

### 7. Run the application

```powershell
python app.py
```

The development server runs at:

```text
http://127.0.0.1:5001
```

The Flask development server must not be used for public production traffic. A production WSGI server should be configured for deployment.

## API Endpoints

### Authentication

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/register` | Register a new user |
| POST | `/login` | Authenticate and obtain a JWT |
| GET | `/test-token` | Verify a JWT |

### Products

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/products` | Retrieve products |
| GET | `/products/<product_id>` | Retrieve a specific product |
| POST | `/products` | Create a product |
| PATCH | `/products/<product_id>` | Update a product |
| DELETE | `/products/<product_id>` | Delete a product |

### Orders

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/orders` | Create an order |
| GET | `/orders` | Retrieve the authenticated user's orders |
| GET | `/orders/<order_id>` | Retrieve a specific order |
| PATCH | `/orders/<order_id>` | Update order status |
| GET | `/orders/joined` | Retrieve order information using joins |
| GET | `/orders/left-joined` | Retrieve order information using left joins |

### HTTP Status Codes

| Endpoint | Success | Common error responses |
|---|---|---|
| POST `/register` | 201 | 400, 409, 429, 503 |
| POST `/login` | 200 | 400, 401, 429, 503 |
| GET `/test-token` | 200 | 401 |
| GET `/products` | 200 | 400, 401, 403 |
| GET `/products/<product_id>` | 200 | 401, 403, 404 |
| POST `/products` | 201 | 400, 401, 403 |
| PATCH `/products/<product_id>` | 200 | 400, 401, 403, 404 |
| DELETE `/products/<product_id>` | 200 | 401, 403, 404 |
| POST `/orders` | 201 | 400, 401, 404, 409, 429, 503 |
| GET `/orders` | 200 | 400, 401 |
| GET `/orders/<order_id>` | 200 | 401, 403, 404 |
| PATCH `/orders/<order_id>` | 200 | 400, 401, 403, 404, 409 |
| GET `/orders/joined` | 200 | 401 |
| GET `/orders/left-joined` | 200 | 401 |

Product endpoint responses may additionally depend on the validation and authorization rules implemented in their route handlers.

## Authentication

Protected endpoints require a valid JWT in the authorization header:

```http
Authorization: Bearer <your_jwt_token>
```

### Register

```bash
curl -X POST http://127.0.0.1:5001/register \
  -H "Content-Type: application/json" \
  -d '{"username":"demo_user","password":"DemoPassword123!"}'
```

### Login

```bash
curl -X POST http://127.0.0.1:5001/login \
  -H "Content-Type: application/json" \
  -d '{"username":"demo_user","password":"DemoPassword123!"}'
```

The login response contains a JWT.

### Retrieve Products

```bash
curl http://127.0.0.1:5001/products
```

### Create an Order

Replace `<JWT_TOKEN>` with the token obtained through login.

```bash
curl -X POST http://127.0.0.1:5001/orders \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer <JWT_TOKEN>" \
  -d '{"items":[{"product_id":1,"quantity":1}]}'
```

## Rate Limiting

The application uses a Redis-backed Token Bucket algorithm to control request frequency on selected endpoints.

### Token Bucket Algorithm

Each rate-limit identity has an independent bucket containing a limited number of tokens.

The algorithm follows these rules:

1. A new bucket starts with its configured capacity.
2. Each request consumes tokens.
3. Requests are allowed when sufficient tokens are available.
4. Requests are rejected when insufficient tokens are available.
5. Tokens are replenished continuously over time.
6. The bucket cannot exceed its configured capacity.

Redis stores the bucket state using hashes.

A Lua script performs the token calculation and state updates atomically, preventing concurrent requests from incorrectly consuming the same tokens.

### Rate-Limit Policies

| Endpoint | Identity | Capacity | Refill Amount | Refill Period |
|---|---|---:|---:|---:|
| POST `/login` | Client IP | 5 | 5 tokens | 60 seconds |
| POST `/login` | Normalized username | 10 | 10 tokens | 300 seconds |
| POST `/register` | Client IP | 3 | 3 tokens | 60 seconds |
| POST `/orders` | Authenticated user ID | 10 | 10 tokens | 60 seconds |

Both login limits must allow a request before password verification proceeds.

### HTTP 429 — Too Many Requests

When a request exceeds its rate limit, the application returns:

```http
HTTP/1.1 429 Too Many Requests
Retry-After: 12
```

Example:

```json
{
    "error": "rate_limit_exceeded",
    "message": "Too many login attempts. Try again later.",
    "retry_after": 12
}
```

The retry time depends on the number of tokens currently available and the configured refill rate.

### Redis Failure Handling

The application follows a fail-closed strategy.

If Redis becomes unavailable, rate-limited requests are rejected with:

```http
HTTP/1.1 503 Service Unavailable
```

Example:

```json
{
    "error": "Rate limiter temporarily unavailable"
}
```

This prevents protected endpoints from bypassing rate limiting when Redis cannot perform the required checks.

Rate limiting resumes when Redis becomes available again.

## Inventory Consistency

Order creation uses a database transaction to reserve inventory.

Stock deduction uses a conditional database update:

```sql
UPDATE products
SET stock = stock - :quantity
WHERE id = :product_id
AND stock >= :quantity;
```

The application checks the affected row count to determine whether stock was successfully reserved.

If any product cannot be reserved, the transaction is rolled back.

Stock deductions, order creation, and order-item creation are committed together.

This protects inventory from overselling when the application encounters competing stock requests.

The initial stock check provides an early validation response. The conditional database update is the actual inventory protection mechanism.

## Design Decisions and Limitations

### Token Bucket instead of Fixed Window

Token Bucket was selected because it allows controlled bursts while replenishing capacity continuously.

It is suitable for endpoints where short bursts of legitimate requests are acceptable.

It does not enforce a strict maximum number of requests in every rolling time interval.

### Redis as Shared Rate-Limit Storage

Redis stores rate-limit state independently of individual Flask application instances.

This allows multiple application instances to share rate-limit information.

Lua scripting ensures that each bucket update executes atomically.

### IP-Based Rate Limiting

Login and registration use `request.remote_addr` as the client identity.

An attacker rotating IP addresses may bypass an IP-only limit.

When deployed behind a reverse proxy, `request.remote_addr` may identify the proxy rather than the original client.

Production deployments must configure trusted proxy handling carefully. Forwarded IP headers should not be trusted from arbitrary clients.

### Account-Based Login Limiting

The login endpoint also uses a normalized username as a rate-limit identity.

This makes it harder to bypass account protection simply by changing IP addresses.

However, account-based limiting introduces a denial-of-service trade-off: an attacker can deliberately exhaust another user's account-level bucket without knowing their password.

The current implementation does not completely eliminate credential-stuffing or account-lockout risks.

### Redis Availability

The application uses fail-closed behavior.

If Redis is unavailable, rate-limited requests receive HTTP 503 instead of bypassing the rate limiter.

This improves protection but means Redis availability is an operational dependency.

### Database Configuration

SQLite is currently used for local development.

Production database configuration and genuine concurrent inventory transaction testing against PostgreSQL remain separate deployment tasks.

### Product Listing

Product listing pagination and filtering are not currently part of the implemented API.

## Running Tests

Run the complete test suite:

```powershell
python -m pytest -v --tb=short
```

The test suite covers:

- User registration and authentication.
- JWT validation.
- Product operations.
- Input validation.
- Order creation and authorization.
- Inventory stock adjustments.
- Order cancellation.
- Atomic stock reservation.
- Registration rate limiting.
- IP-based login rate limiting.
- Account-based login rate limiting.
- Redis failure handling.
- Token Bucket initialization and consumption.
- Token replenishment.
- Maximum bucket capacity.
- Concurrent Redis requests.
- Independent user rate-limit buckets.

### Redis Integration Tests

Redis integration tests execute against an actual Redis instance.

When Redis is unavailable, these tests are skipped rather than failing the entire local test run.

Start Redis before executing the full Redis integration tests.

```powershell
docker exec inventory-rate-limiter-redis redis-cli ping
```

The API route tests use an in-memory SQLite database and disable rate limiting through their test configuration where appropriate.

Redis algorithm tests exercise the actual Redis Lua implementation.

## Key Backend Concepts

This project provides practical experience with:

- RESTful API design and HTTP status codes.
- Authentication versus authorization.
- JWT-based authentication.
- Password hashing and credential validation.
- Role-based access control.
- SQLAlchemy ORM and database models.
- Repository and service-layer separation.
- Database transactions and rollback.
- Atomic conditional database updates.
- Inventory consistency.
- Redis data structures.
- Token Bucket rate limiting.
- Redis Lua scripting and atomic execution.
- Concurrent request handling.
- Failure handling and service recovery.
- Automated testing with Pytest.

### Four-Layer Login Protection

The login endpoint uses four layers of protection.

**Layer 1: IP-Based Rate Limiting**

Limits all login requests from a single IP address.

- Capacity: 5 requests.
- Refill period: 60 seconds.
- Algorithm: Redis Token Bucket.

**Layer 2: Account + IP Failure Tracking**

Tracks incorrect password attempts for each username and IP combination.

- Maximum: 5 failures.
- Time window: 15 minutes.
- Only failed authentication attempts are counted.
- Different IP addresses have independent failure counters.

**Layer 3: Account-Wide Failure Tracking**

Tracks failed login attempts across all IP addresses for an account.

- Maximum: 20 failures.
- Time window: 1 hour.
- Known IP addresses can continue attempting authentication.
- Unknown IP addresses are temporarily blocked after the threshold is reached.

An IP becomes known after a successful login and remains recorded for approximately 30 days.

**Layer 4: Global Login Monitoring**

Monitors failed login attempts across the application.

- Monitoring window: 5 minutes.
- Warning threshold: 100 failures.
- Generates an application log warning when the threshold is reached.
- Does not automatically block all users.

### Design Decisions and Limitations

- Redis stores login failure counters and known IP information.
- Redis Lua scripts perform failure-counter updates atomically.
- IP addresses and account identifiers are hashed before being used in Redis keys.
- Account-based failure tracking avoids globally locking an account because of attempts from an unknown IP.
- Known IP recognition depends on a previous successful login from that IP.
- Users changing networks may be treated as unknown IPs.
- The IP-based limiter depends on correctly identifying the client IP. Reverse-proxy deployments require trusted proxy configuration.
- Redis availability is required for protected authentication operations. Redis failures result in HTTP 503 responses.
- Global monitoring generates warnings but does not currently provide automated alerting or incident response.

### Concurrent Login Attempts

Login failure checking and failure recording currently happen in separate Redis operations.

Multiple simultaneous login requests may pass the failure check before earlier failures are recorded. This can temporarily exceed the configured failure limit.

The IP-based Token Bucket provides an additional request limit, but it does not completely eliminate this race condition.

A future improvement is to combine the check-and-record operations into a single atomic Redis Lua script.
### Shared IP and Login Restrictions

- Layer 1 counts all login requests, including successful logins. Users sharing an office, college, or campus network may collectively reach the IP rate limit.
- Layer 2 blocks an account + IP combination after five failed attempts within 15 minutes. Even a subsequent correct password from that same IP will be rejected until the failure window expires.
- These restrictions are intentional trade-offs between security and usability.
## Repository

GitHub:

https://github.com/piyushmittal02/inventory_order_api