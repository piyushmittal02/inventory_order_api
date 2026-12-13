import pytest
from uuid import uuid4
from redis.exceptions import RedisError

from app import app
from rate_limiting.redis_client import get_redis_client
from rate_limiting.login_protection import (
    check_login_failures,
    record_login_failure,
    generate_failure_key,
)
from rate_limiting.login_protection import (
    mark_known_ip,
    is_known_ip,
    generate_known_ips_key
)  
from rate_limiting.login_protection import record_login_monitoring
 

@pytest.fixture
def redis_client():

    with app.app_context():

        client = get_redis_client()

        try:
            client.ping()
        except RedisError as error:
            pytest.skip(f"Redis unavailable: {error}")

        yield client


def test_account_ip_failure_limit(redis_client):

    identity = f"test-user:{uuid4().hex}"

    key = generate_failure_key(
        "account_ip",
        identity
    )

    window_ms = 15 * 60 * 1000
    limit = 5

    try:

        initial = check_login_failures(
            "account_ip",
            identity,
            window_ms,
            limit
        )

        assert initial["blocked"] is False
        assert initial["count"] == 0

        # Record five failed attempts
        for expected_count in range(1, 6):

            result = record_login_failure(
                "account_ip",
                identity,
                window_ms,
                limit
            )

            assert result["count"] == expected_count

        # The next check should block this identity
        blocked = check_login_failures(
            "account_ip",
            identity,
            window_ms,
            limit
        )

        assert blocked["blocked"] is True
        assert blocked["count"] == 5
        assert blocked["retry_after_ms"] > 0

    finally:
        redis_client.delete(key)

def test_known_ip_storage(redis_client):

    username = f"test-user-{uuid4().hex}"

    known_ip = "192.0.2.10"
    unknown_ip = "192.0.2.20"

    ttl_ms = 30 * 24 * 60 * 60 * 1000

    key = generate_known_ips_key(username)

    try:
        # Mark successful login IP
        result = mark_known_ip(
            account_identity=username,
            ip_address=known_ip,
            ttl_ms=ttl_ms
        )

        assert result is True

        # Known IP should be recognized
        assert is_known_ip(
            username,
            known_ip,
            ttl_ms
        ) is True

        # Different IP should not be recognized
        assert is_known_ip(
            username,
            unknown_ip,
            ttl_ms
        ) is False

    finally:
        redis_client.delete(key)
  
def test_global_login_monitoring(redis_client):

    username = f"test-user-{uuid4().hex}"

    account_key = generate_failure_key(
        "account",
        username
    )

    global_key = "login_monitoring:global"

    try:
        # Start with clean monitoring keys
        redis_client.delete(account_key, global_key)

        # Record first failure
        first = record_login_monitoring(
            account_identity=username,
            account_window_ms=60 * 60 * 1000,
            global_window_ms=5 * 60 * 1000
        )

        assert first["account_count"] == 1
        assert first["global_count"] == 1

        # Record second failure
        second = record_login_monitoring(
            account_identity=username,
            account_window_ms=60 * 60 * 1000,
            global_window_ms=5 * 60 * 1000
        )

        assert second["account_count"] == 2
        assert second["global_count"] == 2

    finally:
        redis_client.delete(account_key, global_key)