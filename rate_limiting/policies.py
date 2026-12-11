RATE_LIMIT_POLICIES = {
    "login": {
        "capacity": 5,
        "refill_amount": 5,
        "refill_period_ms": 60_000,
        "request_cost": 1
    },

    "create_order": {
        "capacity": 10,
        "refill_amount": 10,
        "refill_period_ms": 60_000,
        "request_cost": 1
    }
}