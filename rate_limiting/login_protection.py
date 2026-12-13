import hashlib
from pathlib import Path
from uuid import uuid4

from flask import current_app

from rate_limiting.redis_client import get_redis_client


# Generate a hashed Redis key
def generate_failure_key(scope, identity):

    identity_hash = hashlib.sha256(
        str(identity).encode("utf-8")
    ).hexdigest()

    return f"login_failures:{scope}:{identity_hash}"


# Load and register the Lua script
def get_failure_script():

    client = get_redis_client()

    script = current_app.extensions.get(
        "login_failure_script"
    )

    if script is None:

        script_path = Path(__file__).with_name(
            "login_failures.lua"
        )

        script = client.register_script(
            script_path.read_text(encoding="utf-8")
        )

        current_app.extensions[
            "login_failure_script"
        ] = script

    return client, script


# Execute login failure operations
def execute_failure_operation(
    operation,
    scope,
    identity,
    window_ms,
    limit
):

    if not identity:
        raise ValueError("Login identity cannot be empty")

    if window_ms <= 0 or limit <= 0:
        raise ValueError("Window and limit must be positive")

    key = generate_failure_key(scope, identity)

    client, script = get_failure_script()

    result = script(
        keys=[key],
        args=[
            operation,
            window_ms,
            limit,
            uuid4().hex
        ]
    )

    return {
        "blocked": bool(int(result[0])),
        "count": int(result[1]),
        "retry_after_ms": int(result[2])
    }


# Check whether login attempts are blocked
def check_login_failures(
    scope,
    identity,
    window_ms,
    limit
):

    return execute_failure_operation(
        "check",
        scope,
        identity,
        window_ms,
        limit
    )


# Record an incorrect password attempt
def record_login_failure(
    scope,
    identity,
    window_ms,
    limit
):

    return execute_failure_operation(
        "record",
        scope,
        identity,
        window_ms,
        limit
    )


# Clear failures after successful authentication
def clear_login_failures(scope, identity):

    return execute_failure_operation(
        "clear",
        scope,
        identity,
        900_000,
        5
    )
    
# Generate a Redis key for an account's known IPs
def generate_known_ips_key(account_identity):

    account_hash = hashlib.sha256(
        str(account_identity).encode("utf-8")
    ).hexdigest()

    return f"login_known_ips:{account_hash}"


# Hash an IP address
def hash_ip_address(ip_address):

    return hashlib.sha256(
        str(ip_address).encode("utf-8")
    ).hexdigest()


# Load the known IP Lua script
def get_known_ips_script():

    client = get_redis_client()

    script = current_app.extensions.get(
        "known_ips_script"
    )

    if script is None:

        script_path = Path(__file__).with_name("known_ips.lua")

        script = client.register_script(
            script_path.read_text(encoding="utf-8")
        )

        current_app.extensions["known_ips_script"] = script

    return client, script


# Mark an IP as known after successful login
def mark_known_ip(account_identity, ip_address, ttl_ms):

    if not account_identity or not ip_address:
        raise ValueError("Account and IP cannot be empty")

    client, script = get_known_ips_script()

    result = script(
        keys=[generate_known_ips_key(account_identity)],
        args=[
            "mark",
            ttl_ms,
            hash_ip_address(ip_address)
        ]
    )

    return bool(result)


# Check whether an IP is known
def is_known_ip(account_identity, ip_address, ttl_ms):

    if not account_identity or not ip_address:
        raise ValueError("Account and IP cannot be empty")

    client, script = get_known_ips_script()

    result = script(
        keys=[generate_known_ips_key(account_identity)],
        args=[
            "check",
            ttl_ms,
            hash_ip_address(ip_address)
        ]
    )

    return bool(result)
  
# Load the login monitoring Lua script
def get_login_monitoring_script():

    client = get_redis_client()

    script = current_app.extensions.get(
        "login_monitoring_script"
    )

    if script is None:

        script_path = Path(__file__).with_name(
            "login_monitoring.lua"
        )

        script = client.register_script(
            script_path.read_text(encoding="utf-8")
        )

        current_app.extensions[
            "login_monitoring_script"
        ] = script

    return script


# Record account-wide and global login failures
def record_login_monitoring(
    account_identity,
    account_window_ms,
    global_window_ms
):

    if not account_identity:
        raise ValueError("Account identity cannot be empty")

    if account_window_ms <= 0 or global_window_ms <= 0:
        raise ValueError("Monitoring windows must be positive")

    account_key = generate_failure_key(
        "account",
        account_identity
    )

    global_key = "login_monitoring:global"

    script = get_login_monitoring_script()

    result = script(
        keys=[account_key, global_key],
        args=[
            account_window_ms,
            global_window_ms,
            uuid4().hex
        ]
    )

    return {
        "account_count": int(result[0]),
        "global_count": int(result[1])
    }