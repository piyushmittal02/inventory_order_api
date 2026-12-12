import pytest
from uuid import uuid4
import time
from app import app
from rate_limiting.redis_client import get_redis_client
from rate_limiting.token_bucket import check_token_bucket
from concurrent.futures import ThreadPoolExecutor
from rate_limiting.limiter import (
    check_rate_limit,
    generate_bucket_key
)
from redis.exceptions import RedisError

@pytest.fixture
def redis_test_client():

    with app.app_context():

        client = get_redis_client()

        try:
            client.ping()

        except RedisError as error:
            pytest.skip(
                f"Redis is unavailable: {error}"
            )

        yield client
@pytest.fixture
def redis_test_key(redis_test_client):

    key = f"test:rate_limit:{uuid4().hex}"

    yield key

    redis_test_client.delete(key)

def test_token_bucket_starts_full_and_rejects_excess_requests(
    redis_test_key
):

    # Consume the initial 3 tokens
    results = []

    for _ in range(3):

        result = check_token_bucket(
            key=redis_test_key,
            capacity=3,
            refill_amount=1,
            refill_period_ms=60000,
            request_cost=1
        )

        results.append(result)

    # All initial 3 requests should be allowed
    assert all(result["allowed"] for result in results)

    # The fourth request should be rejected
    blocked_result = check_token_bucket(
        key=redis_test_key,
        capacity=3,
        refill_amount=1,
        refill_period_ms=60000,
        request_cost=1
    )

    assert blocked_result["allowed"] is False

    assert blocked_result["remaining_tokens"] < 1

    assert 0 < blocked_result["retry_after_ms"] <= 60000
    
def test_token_bucket_refills_after_time(redis_test_key):

    # Consume both initial tokens
    for _ in range(2):
        result = check_token_bucket(
            key=redis_test_key,
            capacity=2,
            refill_amount=1,
            refill_period_ms=1000,
            request_cost=1
        )

        assert result["allowed"] is True

    # Third request should be rejected
    blocked_result = check_token_bucket(
        key=redis_test_key,
        capacity=2,
        refill_amount=1,
        refill_period_ms=1000,
        request_cost=1
    )

    assert blocked_result["allowed"] is False

    # Wait for one token to refill
    time.sleep(1.1)

    # Try again
    refilled_result = check_token_bucket(
        key=redis_test_key,
        capacity=2,
        refill_amount=1,
        refill_period_ms=1000,
        request_cost=1
    )

    assert refilled_result["allowed"] is True
    
def test_token_bucket_never_exceeds_capacity(redis_test_key):

    # Consume both initial tokens
    for _ in range(2):
        result = check_token_bucket(
            key=redis_test_key,
            capacity=2,
            refill_amount=1,
            refill_period_ms=1000,
            request_cost=1
        )

        assert result["allowed"] is True

    # Wait long enough to refill beyond capacity
    time.sleep(2.1)

    # Consume the replenished tokens
    first = check_token_bucket(
        key=redis_test_key,
        capacity=2,
        refill_amount=1,
        refill_period_ms=1000
    )

    second = check_token_bucket(
        key=redis_test_key,
        capacity=2,
        refill_amount=1,
        refill_period_ms=1000
    )

    third = check_token_bucket(
        key=redis_test_key,
        capacity=2,
        refill_amount=1,
        refill_period_ms=1000
    )

    assert first["allowed"] is True
    assert second["allowed"] is True
    assert third["allowed"] is False
    
def test_token_bucket_handles_concurrent_requests(redis_test_key):

    capacity = 5

    def send_request(_):

        # Each thread needs its own Flask application context
        with app.app_context():

            return check_token_bucket(
                key=redis_test_key,
                capacity=capacity,
                refill_amount=1,
                refill_period_ms=3600000,
                request_cost=1
            )

    # Send 20 requests concurrently
    with ThreadPoolExecutor(max_workers=20) as executor:

        results = list(
            executor.map(send_request, range(20))
        )

    # Count successful and rejected requests
    allowed_count = sum(
        1 for result in results
        if result["allowed"]
    )

    rejected_count = sum(
        1 for result in results
        if not result["allowed"]
    )

    assert allowed_count == 5
    assert rejected_count == 15
    
def test_different_users_have_independent_buckets(redis_test_client):
    identity_a = f"user-a-{uuid4().hex}"
    identity_b = f"user-b-{uuid4().hex}"

    key_a = generate_bucket_key("login", identity_a)
    key_b = generate_bucket_key("login", identity_b)

    with app.app_context():

        client = redis_test_client
        try:
            # User A consumes all 5 tokens
            for _ in range(5):
                result = check_rate_limit("login", identity_a)
                assert result["allowed"] is True

            # User A should now be blocked
            blocked = check_rate_limit("login", identity_a)
            assert blocked["allowed"] is False

            # User B should still be allowed
            user_b_result = check_rate_limit("login", identity_b)
            assert user_b_result["allowed"] is True

        finally:
            # Clean up only these test keys
            client.delete(key_a, key_b)