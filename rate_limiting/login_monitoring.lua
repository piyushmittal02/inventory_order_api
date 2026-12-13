local account_window_ms = tonumber(ARGV[1])
local global_window_ms = tonumber(ARGV[2])
local event_id = ARGV[3]

-- Get Redis server time
local time = redis.call("TIME")

local now_ms =
    tonumber(time[1]) * 1000 +
    math.floor(tonumber(time[2]) / 1000)

-- Clean old account failures
redis.call(
    "ZREMRANGEBYSCORE",
    KEYS[1],
    "-inf",
    now_ms - account_window_ms
)

-- Clean old global failures
redis.call(
    "ZREMRANGEBYSCORE",
    KEYS[2],
    "-inf",
    now_ms - global_window_ms
)

-- Record the failure in both counters
redis.call("ZADD", KEYS[1], now_ms, event_id)
redis.call("ZADD", KEYS[2], now_ms, event_id)

-- Set expiration
redis.call("PEXPIRE", KEYS[1], account_window_ms)
redis.call("PEXPIRE", KEYS[2], global_window_ms)

local account_count = redis.call("ZCARD", KEYS[1])
local global_count = redis.call("ZCARD", KEYS[2])

return {account_count, global_count}