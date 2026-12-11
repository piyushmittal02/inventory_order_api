import redis
from flask import current_app


def get_redis_client():

    client = current_app.extensions.get("rate_limiter_redis")

    if client is None:
        client = redis.Redis.from_url(
            current_app.config["REDIS_URL"],
            decode_responses=True,
            socket_connect_timeout=2,
            socket_timeout=2
        )

        current_app.extensions["rate_limiter_redis"] = client

    return client