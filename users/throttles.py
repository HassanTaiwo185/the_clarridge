from django.conf import settings
from django.core.cache import caches
from django.core.cache.backends.base import InvalidCacheBackendError
from rest_framework.throttling import ScopedRateThrottle


class AuthRateThrottle(ScopedRateThrottle):
    """
    Per-IP rate limits for public endpoints: login, register, OTP, password reset, and the
    public forms (contact, applications, testimonials).

    Counters live in the in-process "throttle" cache, not Redis, so login keeps working
    even if Redis is down. Each gunicorn worker counts separately, so the real ceiling is
    rate x workers; the OTP guess limit (in Redis, shared) is the hard brute-force stop. Each view sets `throttle_scope`; rates are in
    REST_FRAMEWORK["DEFAULT_THROTTLE_RATES"].
    """

    @property
    def cache(self):
        try:
            return caches["throttle"]
        except InvalidCacheBackendError:
            return caches["default"]

    def allow_request(self, request, view):
        if not getattr(settings, "AUTH_THROTTLE_ENABLED", True):
            return True
        return super().allow_request(request, view)
