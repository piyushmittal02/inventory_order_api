from redis.exceptions import RedisError
from werkzeug.security import check_password_hash as real_check_password_hash

def test_register_user_returns_201(client):
    response = client.post(
        "/register",
        json={
            "username": "pytest_user",
            "password": "TestPassword123!"
        }
    )

    assert response.status_code == 201

def test_login_with_valid_credentials_returns_200(client):
    # First, register a user
    client.post(
        "/register",
        json={
            "username": "pytest_login_user",
            "password": "TestPassword123!"
        }
    )

    # Then, log in with the same credentials
    response = client.post(
        "/login",
        json={
            "username": "pytest_login_user",
            "password": "TestPassword123!"
        }
    )

    assert response.status_code == 200
    data = response.get_json()

    assert "token" in data
    assert isinstance(data["token"], str)
    assert data["token"]
    
def test_login_with_invalid_password_returns_401(client):
    # Register a user
    client.post(
        "/register",
        json={
            "username": "pytest_wrong_password_user",
            "password": "CorrectPassword123!"
        }
    )

    # Attempt login with the wrong password
    response = client.post(
        "/login",
        json={
            "username": "pytest_wrong_password_user",
            "password": "WrongPassword123!"
        }
    )

    assert response.status_code == 401
    
def test_login_with_nonexistent_user_returns_401(client):
    response = client.post(
        "/login",
        json={
            "username": "unknown_pytest_user",
            "password": "TestPassword123!"
        }
    )

    assert response.status_code == 401
    
def test_register_does_not_return_password_data(client):
    response = client.post(
        "/register",
        json={
            "username": "pytest_security_user",
            "password": "TestPassword123!"
        }
    )

    assert response.status_code == 201

    data = response.get_json()

    assert "password" not in data
    assert "password_hash" not in data
    
def test_register_duplicate_username_returns_409(client):
    payload = {
        "username": "duplicate_test_user",
        "password": "TestPassword123!"
    }

    # Register the username for the first time
    first_response = client.post(
        "/register",
        json=payload
    )

    assert first_response.status_code == 201

    # Try registering the same username again
    second_response = client.post(
        "/register",
        json=payload
    )

    assert second_response.status_code == 409
    
def test_register_without_password_returns_400(client):
    response = client.post(
        "/register",
        json={
            "username": "pytest_missing_password_user"
        }
    )

    assert response.status_code == 400
    
def test_register_without_username_returns_400(client):
    response = client.post(
        "/register",
        json={
            "password": "TestPassword123!"
        }
    )

    assert response.status_code == 400

def test_register_with_empty_username_returns_400(client):
    response = client.post(
        "/register",
        json={
            "username": "   ",
            "password": "TestPassword123!"
        }
    )

    assert response.status_code == 400
    
def test_register_with_empty_password_returns_400(client):
    response = client.post(
        "/register",
        json={
            "username": "pytest_empty_password_user",
            "password": ""
        }
    )

    assert response.status_code == 400
    

def test_register_with_non_string_password_returns_400(client):
    response = client.post(
        "/register",
        json={
            "username": "pytest_invalid_password_type",
            "password": 12345678
        }
    )

    assert response.status_code == 400
    
def test_register_with_non_string_username_returns_400(client):
    response = client.post(
        "/register",
        json={
            "username": 12345,
            "password": "TestPassword123!"
        }
    )

    assert response.status_code == 400
    
def test_login_without_password_returns_400(client):
    # Register a user first
    client.post(
        "/register",
        json={
            "username": "pytest_missing_login_password",
            "password": "TestPassword123!"
        }
    )

    # Attempt login without providing a password
    response = client.post(
        "/login",
        json={
            "username": "pytest_missing_login_password"
        }
    )

    assert response.status_code == 400
    
def test_login_without_username_returns_400(client):
    response = client.post(
        "/login",
        json={
            "password": "TestPassword123!"
        }
    )

    assert response.status_code == 400
    
def test_login_with_empty_username_returns_400(client):
    response = client.post(
        "/login",
        json={
            "username": "   ",
            "password": "TestPassword123!"
        }
    )

    assert response.status_code == 400
    
def test_login_with_empty_password_returns_400(client):
    # Register a user first
    register_response = client.post(
        "/register",
        json={
            "username": "pytest_empty_login_password",
            "password": "CorrectPassword123!"
        }
    )

    assert register_response.status_code == 201

    # Attempt login with an empty password
    response = client.post(
        "/login",
        json={
            "username": "pytest_empty_login_password",
            "password": ""
        }
    )

    assert response.status_code == 400
    
def test_login_with_non_string_password_returns_400(client):
    # Register a user with a valid password
    client.post(
        "/register",
        json={
            "username": "pytest_password_type_user",
            "password": "CorrectPassword123!"
        }
    )

    # Attempt login with a numeric password
    response = client.post(
        "/login",
        json={
            "username": "pytest_password_type_user",
            "password": 12345678
        }
    )

    assert response.status_code == 400

def test_login_with_non_string_username_returns_400(client):
    response = client.post(
        "/login",
        json={
            "username": 12345,
            "password": "TestPassword123!"
        }
    )

    assert response.status_code == 400
    
def test_register_rate_limit_allows_request(client, monkeypatch):

    monkeypatch.setitem(
        client.application.config,
        "RATE_LIMIT_ENABLED",
        True
    )

    calls = []

    def fake_check_rate_limit(policy_name, identity):

        calls.append((policy_name, identity))

        return {
            "allowed": True,
            "remaining_tokens": 2,
            "retry_after_ms": 0
        }

    monkeypatch.setattr(
        "routes.auth_routes.check_rate_limit",
        fake_check_rate_limit
    )

    response = client.post(
        "/register",
        json={
            "username": "pytest_rate_allowed",
            "password": "TestPassword123!"
        }
    )

    assert response.status_code == 201

    assert len(calls) == 1
    assert calls[0][0] == "register"
    assert calls[0][1]

def test_register_rate_limit_exceeded(client, monkeypatch):

    monkeypatch.setitem(
        client.application.config,
        "RATE_LIMIT_ENABLED",
        True
    )

    def fake_check_rate_limit(policy_name, identity):

        return {
            "allowed": False,
            "remaining_tokens": 0,
            "retry_after_ms": 15000
        }

    monkeypatch.setattr(
        "routes.auth_routes.check_rate_limit",
        fake_check_rate_limit
    )

    response = client.post(
        "/register",
        json={
            "username": "pytest_rate_blocked",
            "password": "TestPassword123!"
        }
    )

    assert response.status_code == 429

    data = response.get_json()

    assert data["error"] == "rate_limit_exceeded"
    assert data["retry_after"] == 15
    assert response.headers["Retry-After"] == "15"
    
def test_register_redis_failure_returns_503(client, monkeypatch):

    monkeypatch.setitem(
        client.application.config,
        "RATE_LIMIT_ENABLED",
        True
    )

    def fake_check_rate_limit(policy_name, identity):

        raise RedisError("Redis unavailable")

    monkeypatch.setattr(
        "routes.auth_routes.check_rate_limit",
        fake_check_rate_limit
    )

    response = client.post(
        "/register",
        json={
            "username": "pytest_redis_failure",
            "password": "TestPassword123!"
        }
    )

    assert response.status_code == 503

    assert response.get_json()["error"] == (
        "Rate limiter temporarily unavailable"
    )
    
def test_login_account_rate_limit_allows_request(client, monkeypatch):

    # Register user while rate limiting is disabled
    client.post(
        "/register",
        json={
            "username": "pytest_account_allowed",
            "password": "TestPassword123!"
        }
    )

    monkeypatch.setitem(
        client.application.config,
        "RATE_LIMIT_ENABLED",
        True
    )

    calls = []

    # Mock IP-based rate limiter
    def fake_check_rate_limit(policy_name, identity):

        calls.append(policy_name)

        return {
            "allowed": True,
            "remaining_tokens": 5,
            "retry_after_ms": 0
        }

    # Mock account + IP failure check
    def fake_check_login_failures(
        scope,
        identity,
        window_ms,
        limit
    ):
        return {
            "blocked": False,
            "count": 0,
            "retry_after_ms": 0
        }

    # Mock clearing failures after successful login
    def fake_clear_login_failures(scope, identity):
        return {
            "blocked": False,
            "count": 0,
            "retry_after_ms": 0
        }

    monkeypatch.setattr(
        "routes.auth_routes.check_rate_limit",
        fake_check_rate_limit
    )

    monkeypatch.setattr(
        "routes.auth_routes.check_login_failures",
        fake_check_login_failures
    )

    monkeypatch.setattr(
        "routes.auth_routes.clear_login_failures",
        fake_clear_login_failures
    )
    def fake_mark_known_ip(account_identity, ip_address, ttl_ms):
      return True

    monkeypatch.setattr(
    "routes.auth_routes.mark_known_ip",
    fake_mark_known_ip
    )

    response = client.post(
        "/login",
        json={
            "username": "pytest_account_allowed",
            "password": "TestPassword123!"
        }
    )
    

    assert response.status_code == 200

    assert "login" in calls

def test_login_account_redis_failure_returns_503(
    client,
    monkeypatch
):

    # Register user
    client.post(
        "/register",
        json={
            "username": "pytest_account_redis_error",
            "password": "TestPassword123!"
        }
    )

    monkeypatch.setitem(
        client.application.config,
        "RATE_LIMIT_ENABLED",
        True
    )

    # Allow IP-based rate limiting
    def fake_check_rate_limit(policy_name, identity):
        return {
            "allowed": True,
            "remaining_tokens": 5,
            "retry_after_ms": 0
        }

    # Simulate Redis failure during account failure check
    def fake_check_login_failures(
        scope,
        identity,
        window_ms,
        limit
    ):
        raise RedisError("Redis unavailable")

    monkeypatch.setattr(
        "routes.auth_routes.check_rate_limit",
        fake_check_rate_limit
    )

    monkeypatch.setattr(
        "routes.auth_routes.check_login_failures",
        fake_check_login_failures
    )

    response = client.post(
        "/login",
        json={
            "username": "pytest_account_redis_error",
            "password": "TestPassword123!"
        }
    )

    assert response.status_code == 503

    assert response.get_json()["error"] == (
        "Rate limiter temporarily unavailable"
    )

def mock_login_protection(
    monkeypatch,
    known_ips=None,
    initial_failures=None,
    initial_global_count=0
):
    failures = initial_failures or {}
    known_ips = known_ips or set()

    monitoring = {
        "global_count": initial_global_count
    }

    def allow_ip(policy_name, identity):
        return {
            "allowed": True,
            "remaining_tokens": 5,
            "retry_after_ms": 0
        }

    def check_failures(scope, identity, window_ms, limit):
        count = failures.get((scope, identity), 0)

        return {
            "blocked": count >= limit,
            "count": count,
            "retry_after_ms": 60000 if count >= limit else 0
        }

    def record_failure(scope, identity, window_ms, limit):
        key = (scope, identity)
        failures[key] = failures.get(key, 0) + 1

    def record_monitoring(
        account_identity,
        account_window_ms,
        global_window_ms
    ):
        key = ("account", account_identity)

        failures[key] = failures.get(key, 0) + 1
        monitoring["global_count"] += 1

        return {
            "account_count": failures[key],
            "global_count": monitoring["global_count"]
        }

    def clear_failures(scope, identity):
        failures[(scope, identity)] = 0

    def is_known(account_identity, ip_address, ttl_ms):
        return (account_identity, ip_address) in known_ips

    def mark_known(account_identity, ip_address, ttl_ms):
        known_ips.add((account_identity, ip_address))
        return True

    monkeypatch.setattr(
        "routes.auth_routes.check_rate_limit",
        allow_ip
    )

    monkeypatch.setattr(
        "routes.auth_routes.check_login_failures",
        check_failures
    )

    monkeypatch.setattr(
        "routes.auth_routes.record_login_failure",
        record_failure
    )

    monkeypatch.setattr(
        "routes.auth_routes.record_login_monitoring",
        record_monitoring
    )

    monkeypatch.setattr(
        "routes.auth_routes.clear_login_failures",
        clear_failures
    )

    monkeypatch.setattr(
        "routes.auth_routes.is_known_ip",
        is_known
    )

    monkeypatch.setattr(
        "routes.auth_routes.mark_known_ip",
        mark_known
    )

    return failures, monitoring


def test_account_ip_failure_limit_blocks_only_that_ip(
    client,
    monkeypatch
):
    client.post(
        "/register",
        json={
            "username": "pytest_layer2",
            "password": "TestPassword123!"
        }
    )

    monkeypatch.setitem(
        client.application.config,
        "RATE_LIMIT_ENABLED",
        True
    )

    mock_login_protection(monkeypatch)

    # Five failed attempts from IP A
    for _ in range(5):
        response = client.post(
            "/login",
            json={
                "username": "pytest_layer2",
                "password": "WrongPassword123!"
            },
            environ_overrides={
                "REMOTE_ADDR": "192.0.2.10"
            }
        )

        assert response.status_code == 401

    # Sixth attempt from IP A is blocked
    response = client.post(
        "/login",
        json={
            "username": "pytest_layer2",
            "password": "WrongPassword123!"
        },
        environ_overrides={
            "REMOTE_ADDR": "192.0.2.10"
        }
    )

    assert response.status_code == 429

    # IP B can still log in
    response = client.post(
        "/login",
        json={
            "username": "pytest_layer2",
            "password": "TestPassword123!"
        },
        environ_overrides={
            "REMOTE_ADDR": "192.0.2.20"
        }
    )

    assert response.status_code == 200

def test_account_wide_limit_allows_known_ip_blocks_unknown_ip(
    client,
    monkeypatch
):
    username = "pytest_layer3"
    known_ip = "192.0.2.30"

    client.post(
        "/register",
        json={
            "username": username,
            "password": "TestPassword123!"
        }
    )

    monkeypatch.setitem(
        client.application.config,
        "RATE_LIMIT_ENABLED",
        True
    )

    initial_failures = {
        ("account", username): 20
    }

    known_ips = {
        (username, known_ip)
    }

    mock_login_protection(
        monkeypatch,
        known_ips=known_ips,
        initial_failures=initial_failures
    )

    # Unknown IP should be blocked
    response = client.post(
        "/login",
        json={
            "username": username,
            "password": "TestPassword123!"
        },
        environ_overrides={
            "REMOTE_ADDR": "192.0.2.40"
        }
    )

    assert response.status_code == 429

    # Previously successful IP should be allowed
    response = client.post(
        "/login",
        json={
            "username": username,
            "password": "TestPassword123!"
        },
        environ_overrides={
            "REMOTE_ADDR": known_ip
        }
    )

    assert response.status_code == 200

def test_global_monitoring_logs_warning(
    client,
    monkeypatch,
    caplog
):
    client.post(
        "/register",
        json={
            "username": "pytest_layer4",
            "password": "TestPassword123!"
        }
    )

    monkeypatch.setitem(
        client.application.config,
        "RATE_LIMIT_ENABLED",
        True
    )

    mock_login_protection(
        monkeypatch,
        initial_global_count=99
    )

    with caplog.at_level("WARNING"):
        response = client.post(
            "/login",
            json={
                "username": "pytest_layer4",
                "password": "WrongPassword123!"
            }
        )

    assert response.status_code == 401

    assert any(
        "High volume of failed login attempts" in record.message
        for record in caplog.records
    )
    
def test_login_uses_password_hash_check_for_unknown_user(
    client,
    monkeypatch
):
    # Register an existing user
    client.post(
        "/register",
        json={
            "username": "timing_test_user",
            "password": "TestPassword123!"
        }
    )

    calls = []

    def spy_check_password_hash(password_hash, password):
        calls.append(password_hash)

        return real_check_password_hash(
            password_hash,
            password
        )

    monkeypatch.setattr(
        "routes.auth_routes.check_password_hash",
        spy_check_password_hash
    )

    # Existing username
    client.post(
        "/login",
        json={
            "username": "timing_test_user",
            "password": "WrongPassword123!"
        }
    )

    # Non-existing username
    response = client.post(
        "/login",
        json={
            "username": "unknown_timing_user",
            "password": "WrongPassword123!"
        }
    )

    assert response.status_code == 401

    # Both requests must perform password verification
    assert len(calls) == 2