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
LOGIN_FAILURE_POLICIES = {
    "account_ip": {
        "limit": 5,
        "window_ms": 15 * 60 * 1000
    },
    "account": {
        "limit": 20,
        "window_ms": 60 * 60 * 1000
    },
    "known_ip_ttl_ms": 30 * 24 * 60 * 60 * 1000
}
LOGIN_MONITORING_POLICY = {
    "global_window_ms": 5 * 60 * 1000,
    "global_threshold": 100
}