local operation = ARGV[1]
local ttl_ms = tonumber(ARGV[2])
local ip_hash = ARGV[3]

-- Get Redis server time
local time = redis.call("TIME")

local now_ms =
    tonumber(time[1]) * 1000 +
    math.floor(tonumber(time[2]) / 1000)

-- Remove IPs older than 30 days
local expiry_time = now_ms - ttl_ms

redis.call(
    "ZREMRANGEBYSCORE",
    KEYS[1],
    "-inf",
    expiry_time
)

-- Mark an IP as known
if operation == "mark" then

    redis.call(
        "ZADD",
        KEYS[1],
        now_ms,
        ip_hash
    )

    redis.call("PEXPIRE", KEYS[1], ttl_ms)

    return 1

-- Check whether an IP is known
elseif operation == "check" then

    local result = redis.call(
        "ZSCORE",
        KEYS[1],
        ip_hash
    )

    if result then
        return 1
    end

    return 0

end

return redis.error_reply("Invalid known IP operation")