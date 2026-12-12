RATE_LIMIT_POLICIES = {
    "login": {
        "capacity": 5,
        "refill_amount": 5,
        "refill_period_ms": 60_000,
        "request_cost": 1
    },
    
    "register": {
    "capacity": 3,
    "refill_amount": 3,
    "refill_period_ms": 60_000,
    "request_cost": 1
    },

    "create_order": {
        "capacity": 10,
        "refill_amount": 10,
        "refill_period_ms": 60_000,
        "request_cost": 1
    },
    
    "login_account": {
    "capacity": 10,
    "refill_amount": 10,
    "refill_period_ms": 300_000,
    "request_cost": 1
    }
}