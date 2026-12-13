import math
from datetime import UTC, datetime, timedelta

import jwt
from flask import Blueprint, jsonify, request
from redis.exceptions import RedisError
from werkzeug.security import check_password_hash, generate_password_hash

from rate_limiting.limiter import check_rate_limit

from rate_limiting.login_protection import (
    check_login_failures,
    record_login_failure,
    clear_login_failures,
    mark_known_ip,
    is_known_ip,
    record_login_monitoring
)

from rate_limiting.policies import (
    LOGIN_FAILURE_POLICIES,
    LOGIN_MONITORING_POLICY
)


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
     # Generate dummy password hash once
    dummy_password_hash = generate_password_hash(
     "dummy-password-for-timing-protection"
    )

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

        existing_user = User.query.filter_by(
            username=username
        ).first()

        if existing_user:
            return jsonify({
                "error": "Username already exists"
            }), 409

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

        rate_limit_enabled = app.config.get(
            "RATE_LIMIT_ENABLED", True
        )

        client_ip = request.remote_addr or "unknown"

        # Layer 1: IP-based rate limiting
        if rate_limit_enabled:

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

        # Validate request
        data = request.get_json()

        if not isinstance(data, dict):
            return jsonify({
                "error": "Request body must be a JSON object"
            }), 400

        if (
            "username" not in data
            or not isinstance(data["username"], str)
            or not data["username"].strip()
        ):
            return jsonify({
                "error": "Username is required"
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

        normalized_username = username.strip().casefold()

        account_ip_identity = (
            f"{normalized_username}:{client_ip}"
        )

        failure_policy = LOGIN_FAILURE_POLICIES["account_ip"]
        account_policy = LOGIN_FAILURE_POLICIES["account"]

        known_ip_ttl_ms = LOGIN_FAILURE_POLICIES[
            "known_ip_ttl_ms"
        ]

        # Layer 2 and Layer 3 checks
        if rate_limit_enabled:

            try:
                # Layer 2: Account + IP failure check
                failure_result = check_login_failures(
                    scope="account_ip",
                    identity=account_ip_identity,
                    window_ms=failure_policy["window_ms"],
                    limit=failure_policy["limit"]
                )

                if failure_result["blocked"]:

                    retry_after = max(
                        1,
                        math.ceil(
                            failure_result["retry_after_ms"] / 1000
                        )
                    )

                    response = jsonify({
                        "error": "Too many failed login attempts",
                        "retry_after": retry_after
                    })

                    response.headers["Retry-After"] = str(retry_after)

                    return response, 429

                # Layer 3: Account-wide failure check
                account_result = check_login_failures(
                    scope="account",
                    identity=normalized_username,
                    window_ms=account_policy["window_ms"],
                    limit=account_policy["limit"]
                )

                if account_result["blocked"]:

                    known = is_known_ip(
                        normalized_username,
                        client_ip,
                        known_ip_ttl_ms
                    )

                    if not known:

                        retry_after = max(
                            1,
                            math.ceil(
                                account_result["retry_after_ms"] / 1000
                            )
                        )

                        response = jsonify({
                            "error": "Too many failed login attempts",
                            "retry_after": retry_after
                        })

                        response.headers["Retry-After"] = str(retry_after)

                        return response, 429

            except RedisError:
                app.logger.exception(
                    "Login failure protection unavailable"
                )

                return jsonify({
                    "error": "Rate limiter temporarily unavailable"
                }), 503

        # Record failed login attempts
        def record_failed_login():

            # Record account + IP failure
            record_login_failure(
                scope="account_ip",
                identity=account_ip_identity,
                window_ms=failure_policy["window_ms"],
                limit=failure_policy["limit"]
            )

            # Record account-wide and global failures
            monitoring_result = record_login_monitoring(
                account_identity=normalized_username,
                account_window_ms=account_policy["window_ms"],
                global_window_ms=LOGIN_MONITORING_POLICY["global_window_ms"]
            )

            # Generate warning when global threshold is reached
            if (
                monitoring_result["global_count"]
                == LOGIN_MONITORING_POLICY["global_threshold"]
            ):
                app.logger.warning(
                    "High volume of failed login attempts: %s in the last 5 minutes",
                    monitoring_result["global_count"]
                )

        # Find user
        user = User.query.filter_by(
            username=username
        ).first()

        # Handle unknown username
        if not user:

            if rate_limit_enabled:
                try:
                    record_failed_login()

                except RedisError:
                    app.logger.exception(
                        "Failed to record login failure"
                    )

                    return jsonify({
                        "error": "Rate limiter temporarily unavailable"
                    }), 503
                    
            check_password_hash(
            dummy_password_hash,
              password
          )

            return jsonify({
                "error": "Invalid username or password"
            }), 401

        # Verify password
        if not check_password_hash(
            user.password_hash,
            password
        ):

            if rate_limit_enabled:
                try:
                    record_failed_login()

                except RedisError:
                    app.logger.exception(
                        "Failed to record login failure"
                    )

                    return jsonify({
                        "error": "Rate limiter temporarily unavailable"
                    }), 503

            return jsonify({
                "error": "Invalid username or password"
            }), 401

        # Successful login
        if rate_limit_enabled:

            try:
                # Clear account + IP failures
                clear_login_failures(
                    scope="account_ip",
                    identity=account_ip_identity
                )

                # Remember successful login IP
                mark_known_ip(
                    account_identity=normalized_username,
                    ip_address=client_ip,
                    ttl_ms=known_ip_ttl_ms
                )

            except RedisError:
                app.logger.exception(
                    "Failed to update login protection state"
                )

                return jsonify({
                    "error": "Rate limiter temporarily unavailable"
                }), 503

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