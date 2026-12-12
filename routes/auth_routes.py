import math
from datetime import UTC, datetime, timedelta

import jwt
from flask import Blueprint, jsonify, request
from redis.exceptions import RedisError
from werkzeug.security import check_password_hash, generate_password_hash

from rate_limiting.limiter import check_rate_limit


# Verify JWT token
def verify_token(app):

    auth_header = request.headers.get("Authorization")

    if not auth_header:
        return None, jsonify({
            "error": "Authorization header is missing"
        }), 401

    if not auth_header.startswith("Bearer "):
        return None, jsonify({
            "error": "Invalid Authorization header"
        }), 401

    token = auth_header.split(" ", 1)[1]

    try:
        payload = jwt.decode(
            token,
            app.config["JWT_SECRET_KEY"],
            algorithms=["HS256"]
        )

        return payload, None, None

    except jwt.ExpiredSignatureError:
        return None, jsonify({
            "error": "Token has expired"
        }), 401

    except jwt.InvalidTokenError:
        return None, jsonify({
            "error": "Invalid token"
        }), 401


# Register authentication routes
def register_auth(app, db, User):

    auth_bp = Blueprint("auth", __name__)

    # Test JWT token
    @auth_bp.get("/test-token")
    def test_token():

        payload, error, status = verify_token(app)

        if error:
            return error, status

        return jsonify({
            "message": "Token is valid",
            "user_id": payload["user_id"],
            "role": payload["role"]
        }), 200

    # Register user
    @auth_bp.post("/register")
    def register():

        # Rate limiting for user registration
        if app.config.get("RATE_LIMIT_ENABLED", True):

            client_ip = request.remote_addr or "unknown"

            try:
                result = check_rate_limit(
                    policy_name="register",
                    identity=client_ip
                )

            except RedisError:
                app.logger.exception(
                    "Redis rate limiter unavailable during registration"
                )

                return jsonify({
                    "error": "Rate limiter temporarily unavailable"
                }), 503

            if not result["allowed"]:

                retry_after = max(
                    1,
                    math.ceil(result["retry_after_ms"] / 1000)
                )

                response = jsonify({
                    "error": "rate_limit_exceeded",
                    "message": "Too many registration attempts. Try again later.",
                    "retry_after": retry_after
                })

                response.headers["Retry-After"] = str(retry_after)

                return response, 429

        # Validate request body
        data = request.get_json()

        if not isinstance(data, dict):
            return jsonify({
                "error": "Request body must be a JSON object"
            }), 400

        if (
            "password" not in data
            or not isinstance(data["password"], str)
            or not data["password"]
        ):
            return jsonify({
                "error": "Password is required"
            }), 400

        if "username" not in data:
            return jsonify({
                "error": "Username is required"
            }), 400

        if (
            not isinstance(data["username"], str)
            or not data["username"].strip()
        ):
            return jsonify({
                "error": "Username must be a non-empty string"
            }), 400

        username = data["username"]
        password = data["password"]

        # Check existing user
        existing_user = User.query.filter_by(
            username=username
        ).first()

        if existing_user:
            return jsonify({
                "error": "Username already exists"
            }), 409

        # Hash password
        password_hash = generate_password_hash(password)

        user = User(
            username=username,
            password_hash=password_hash
        )

        db.session.add(user)
        db.session.commit()

        return jsonify({
            "message": "User registered successfully"
        }), 201

    # Login user
    @auth_bp.post("/login")
    def login():

        # IP-based rate limiting
        if app.config.get("RATE_LIMIT_ENABLED", True):

            client_ip = request.remote_addr or "unknown"

            try:
                result = check_rate_limit(
                    policy_name="login",
                    identity=client_ip
                )

            except RedisError:
                app.logger.exception(
                    "Redis rate limiter unavailable during login"
                )

                return jsonify({
                    "error": "Rate limiter temporarily unavailable"
                }), 503

            if not result["allowed"]:

                retry_after = max(
                    1,
                    math.ceil(result["retry_after_ms"] / 1000)
                )

                response = jsonify({
                    "error": "rate_limit_exceeded",
                    "message": "Too many login attempts. Try again later.",
                    "retry_after": retry_after
                })

                response.headers["Retry-After"] = str(retry_after)

                return response, 429

        # Validate request body
        data = request.get_json()

        if not isinstance(data, dict):
            return jsonify({
                "error": "Request body must be a JSON object"
            }), 400

        if "username" not in data:
            return jsonify({
                "error": "Username is required"
            }), 400

        if (
            not isinstance(data["username"], str)
            or not data["username"].strip()
        ):
            return jsonify({
                "error": "Username must be a non-empty string"
            }), 400

        if (
            "password" not in data
            or not isinstance(data["password"], str)
            or not data["password"]
        ):
            return jsonify({
                "error": "Password is required"
            }), 400

        username = data["username"]
        password = data["password"]

        # Account-based rate limiting
        if app.config.get("RATE_LIMIT_ENABLED", True):

            account_identity = username.strip().casefold()

            try:
                account_result = check_rate_limit(
                    policy_name="login_account",
                    identity=account_identity
                )

            except RedisError:
                app.logger.exception(
                    "Redis rate limiter unavailable during account login check"
                )

                return jsonify({
                    "error": "Rate limiter temporarily unavailable"
                }), 503

            if not account_result["allowed"]:

                retry_after = max(
                    1,
                    math.ceil(
                        account_result["retry_after_ms"] / 1000
                    )
                )

                response = jsonify({
                    "error": "rate_limit_exceeded",
                    "message": "Too many login attempts for this account. Try again later.",
                    "retry_after": retry_after
                })

                response.headers["Retry-After"] = str(retry_after)

                return response, 429

        # Find user
        user = User.query.filter_by(
            username=username
        ).first()

        if not user:
            return jsonify({
                "error": "Invalid username or password"
            }), 401

        # Verify password
        if not check_password_hash(
            user.password_hash,
            password
        ):
            return jsonify({
                "error": "Invalid username or password"
            }), 401

        # Generate JWT
        payload = {
            "user_id": user.id,
            "role": user.role,
            "exp": datetime.now(UTC) + timedelta(hours=1)
        }

        token = jwt.encode(
            payload,
            app.config["JWT_SECRET_KEY"],
            algorithm="HS256"
        )

        return jsonify({
            "message": "Login successful",
            "token": token
        }), 200

    # Register Blueprint with Flask
    app.register_blueprint(auth_bp)