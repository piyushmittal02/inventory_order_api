-- Get input values

local key = KEYS[1]

local capacity = tonumber(ARGV[1])
local refill_amount = tonumber(ARGV[2])
local refill_period_ms = tonumber(ARGV[3])
local request_cost = tonumber(ARGV[4])


-- Validate configuration

if not capacity or not refill_amount
   or not refill_period_ms or not request_cost
   or capacity <= 0 or refill_amount <= 0
   or refill_period_ms <= 0 or request_cost <= 0
   or request_cost > capacity then

    return redis.error_reply("Invalid token bucket configuration")
end


-- Get current time from Redis

local time = redis.call("TIME")

local current_time_ms =
    tonumber(time[1]) * 1000
    + math.floor(tonumber(time[2]) / 1000)


-- Read existing bucket state

local tokens = tonumber(redis.call("HGET", key, "tokens"))
local last_refill_ms =
    tonumber(redis.call("HGET", key, "last_refill_ms"))


-- Initialize a new bucket if necessary

if not tokens or not last_refill_ms then

    tokens = capacity
    last_refill_ms = current_time_ms

end


-- Calculate elapsed time

local effective_time_ms = math.max(
    current_time_ms,
    last_refill_ms
)

local elapsed_time_ms = effective_time_ms - last_refill_ms


-- Calculate token refill

local refill_rate = refill_amount / refill_period_ms

local new_tokens = elapsed_time_ms * refill_rate

tokens = math.min(
    capacity,
    math.max(0, tokens) + new_tokens
)


-- Update timestamp

last_refill_ms = effective_time_ms


-- Check whether the request is allowed

local allowed = 0
local retry_after_ms = 0

if tokens >= request_cost then

    tokens = tokens - request_cost
    allowed = 1

else

    local missing_tokens = request_cost - tokens

    retry_after_ms = math.ceil(
        missing_tokens / refill_rate
    )

end


-- Save updated bucket state

redis.call(
    "HSET",
    key,
    "tokens", tostring(tokens),
    "last_refill_ms", tostring(last_refill_ms)
)


-- Set expiration

local ttl_ms = math.ceil(
    capacity * refill_period_ms / refill_amount
)

redis.call("PEXPIRE", key, ttl_ms)


-- Return result

return {
    allowed,
    string.format("%.17g", tokens),
    retry_after_ms
}