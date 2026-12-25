"""Counts requests in Redis, so that all server processes share the numbers."""

from hashlib import sha256
from time import time

from django.core.cache import cache
from django.http import HttpRequest
from rest_framework.throttling import BaseThrottle


def address_of(request: HttpRequest) -> str:
    """The address of the visitor. NUM_PROXIES in the settings keeps them from making one up."""
    return BaseThrottle().get_ident(request)


def too_many(action: str, per_minute: int) -> bool:
    """Counts the action, and tells whether this minute had more of them than allowed."""
    # A key for every minute, which lives longer than the minute. So it cannot expire in between.
    key = sha256(f"{action} {int(time() // 60)}".encode()).hexdigest()
    cache.add(key, 0, timeout=120)
    return cache.incr(key) > per_minute
