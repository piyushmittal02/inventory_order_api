from pathlib import Path

from flask import current_app

from rate_limiting.redis_client import get_redis_client


def get_token_bucket_script():

    script = current_app.extensions.get(
        "rate_limiter_token_bucket_script"
    )

    if script is None:

        script_path = Path(__file__).with_name("token_bucket.lua")

        script_source = script_path.read_text(encoding="utf-8")

        client = get_redis_client()

        script = client.register_script(script_source)

        current_app.extensions[
            "rate_limiter_token_bucket_script"
        ] = script

    return script


def check_token_bucket(
    key,
    capacity,
    refill_amount,
    refill_period_ms,
    request_cost=1
):

    script = get_token_bucket_script()

    result = script(
        keys=[key],
        args=[
            capacity,
            refill_amount,
            refill_period_ms,
            request_cost
        ]
    )

    allowed, remaining_tokens, retry_after_ms = result

    return {
        "allowed": bool(int(allowed)),
        "remaining_tokens": float(remaining_tokens),
        "retry_after_ms": int(retry_after_ms)
    }