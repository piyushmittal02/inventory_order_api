import hashlib

from rate_limiting.policies import RATE_LIMIT_POLICIES
from rate_limiting.token_bucket import check_token_bucket


def generate_bucket_key(policy_name, identity):

    identity_hash = hashlib.sha256(
        str(identity).encode("utf-8")
    ).hexdigest()

    return f"rate_limit:{policy_name}:{identity_hash}"


def check_rate_limit(policy_name, identity):

    if identity is None or not str(identity).strip():
        raise ValueError("Rate-limit identity cannot be empty")

    policy = RATE_LIMIT_POLICIES.get(policy_name)

    if policy is None:
        raise ValueError(f"Unknown rate-limit policy: {policy_name}")

    key = generate_bucket_key(policy_name, identity)

    return check_token_bucket(
        key=key,
        **policy
    )