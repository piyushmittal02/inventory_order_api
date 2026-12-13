local operation = ARGV[1]
local window_ms = tonumber(ARGV[2])
local limit = tonumber(ARGV[3])

-- Use Redis server time
local time = redis.call("TIME")

local now_ms =
    tonumber(time[1]) * 1000 +
    math.floor(tonumber(time[2]) / 1000)

local window_start = now_ms - window_ms

-- Remove failures outside the rolling window
redis.call(
    "ZREMRANGEBYSCORE",
    KEYS[1],
    "-inf",
    window_start
)

-- Check whether the identity is blocked
if operation == "check" then

    local count = redis.call("ZCARD", KEYS[1])

    if count >= limit then

        local oldest = redis.call(
            "ZRANGE",
            KEYS[1],
            0,
            0,
            "WITHSCORES"
        )

        local retry_after_ms =
            tonumber(oldest[2]) + window_ms - now_ms

        return {1, count, retry_after_ms}
    end

    return {0, count, 0}

-- Record a failed login
elseif operation == "record" then

    local member = ARGV[4]

    redis.call(
        "ZADD",
        KEYS[1],
        now_ms,
        member
    )

    redis.call("PEXPIRE", KEYS[1], window_ms)

    return {0, redis.call("ZCARD", KEYS[1]), 0}

-- Clear failures after successful authentication
elseif operation == "clear" then

    redis.call("DEL", KEYS[1])

    return {0, 0, 0}

end

return redis.error_reply("Invalid login failure operation")