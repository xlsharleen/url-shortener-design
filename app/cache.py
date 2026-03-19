import redis
from redis.exceptions import RedisError

REDIS_HOST = "localhost"
REDIS_PORT = 6379
REDIS_DB = 0

REDIS_CACHE_TTL = 3600
REDIS_NULL_TTL = 60
REDIS_LOCK_TTL = 10

NULL_CACHE_VALUE = "__NULL__"

redis_client = redis.Redis(
    host=REDIS_HOST,
    port=REDIS_PORT,
    db=REDIS_DB,
    decode_responses=True,
)

def build_url_cache_key(short_code: str) -> str:
    return f"short:url:{short_code}"

def build_lock_key(short_code: str) -> str:
    return f"lock:short:url:{short_code}"

def build_click_key(short_code: str) -> str:
    return f"short:click:{short_code}"

def get_cached_value(short_code: str) -> str | None:
    key = build_url_cache_key(short_code)
    try:
        return redis_client.get(key)
    except RedisError:
        return None

def set_long_url_to_cache(short_code: str, long_url: str, ttl: int = REDIS_CACHE_TTL) -> None:
    key = build_url_cache_key(short_code)
    try:
        redis_client.setex(key, ttl, long_url)
    except RedisError:
        pass

def set_null_to_cache(short_code: str, ttl: int = REDIS_NULL_TTL) -> None:
    key = build_url_cache_key(short_code)
    try:
        redis_client.setex(key, ttl, NULL_CACHE_VALUE)
    except RedisError:
        pass

def delete_long_url_from_cache(short_code: str) -> None:
    key = build_url_cache_key(short_code)
    try:
        redis_client.delete(key)
    except RedisError:
        pass

def try_acquire_lock(short_code: str, ttl: int = REDIS_LOCK_TTL) -> bool:
    lock_key = build_lock_key(short_code)
    try:
        return bool(redis_client.set(lock_key, "1", nx=True, ex=ttl))
    except RedisError:
        return False

def release_lock(short_code: str) -> None:
    lock_key = build_lock_key(short_code)
    try:
        redis_client.delete(lock_key)
    except RedisError:
        pass

def incr_click(short_code: str) -> None:
    key = build_click_key(short_code)
    try:
        redis_client.incr(key)
    except RedisError:
        pass

def get_click_count(short_code: str) -> int:
    key = build_click_key(short_code)
    try:
        val = redis_client.get(key)
        return int(val) if val is not None else 0
    except RedisError:
        return 0

def get_all_click_keys():
    try:
        cursor = 0
        keys = []
        while True:
            cursor, batch = redis_client.scan(cursor=cursor, match="short:click:*", count=100)
            keys.extend(batch)
            if cursor == 0:
                break
        return keys
    except RedisError:
        return []

def get_and_delete_click_count_by_key(key: str) -> int:
    try:
        val = redis_client.execute_command("GETDEL", key)
        return int(val) if val is not None else 0
    except RedisError:
        return 0

def extract_short_code_from_click_key(key: str) -> str:
    return key.split("short:click:", 1)[1]