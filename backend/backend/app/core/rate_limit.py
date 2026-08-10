"""
Shared rate limiter (slowapi, backed by an in-memory store by default).

In-memory means limits are per-process — fine for a single backend
instance, but if you ever run multiple replicas behind a load balancer,
switch the storage_uri to Redis (slowapi supports it out of the box:
Limiter(key_func=..., storage_uri="redis://...")) so limits are shared
across instances instead of each one tracking separately.
"""
from slowapi import Limiter
from slowapi.util import get_remote_address

limiter = Limiter(key_func=get_remote_address)
