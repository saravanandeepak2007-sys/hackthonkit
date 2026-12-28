"""Small text cache for derived, non-sensitive data. Fall back on a miss."""

from .common import IntegrationError, credential, host, identifier, require


def client(domain, user, password, ca_file, *, factory=None):
    require(ca_file)
    kwargs = dict(
        host=host(domain),
        username=identifier(user),
        password=credential(password),
        ssl=True,
        ssl_ca_certs=str(ca_file),
        ssl_cert_reqs="required",
        ssl_check_hostname=True,
        socket_connect_timeout=2,
        socket_timeout=2,
        decode_responses=True,
    )
    if factory is None:
        from redis import Redis
        from redis.backoff import NoBackoff
        from redis.retry import Retry

        factory = Redis
        kwargs["retry"] = Retry(NoBackoff(), 0)
    try:
        return factory(**kwargs)
    except Exception:
        raise IntegrationError("Cache initialization failed") from None


def read(cache, tenant, key):
    name = f"demo:{identifier(tenant)}:{identifier(key)}"
    try:
        result = cache.get(name)
    except Exception:
        return None
    return result if isinstance(result, str) and len(result) <= 4096 else None


def write(cache, tenant, key, value, *, ttl=60):
    name = f"demo:{identifier(tenant)}:{identifier(key)}"
    require(type(ttl) is int and 1 <= ttl <= 3600 and isinstance(value, str) and len(value) <= 4096)
    try:
        return bool(cache.set(name, value, ex=ttl))
    except Exception:
        return False
