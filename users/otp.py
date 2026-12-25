import hmac
import json
import logging
import secrets

from django.core.cache import cache
from rest_framework.exceptions import APIException

from common.email import send_transactional_email

logger = logging.getLogger(__name__)

OTP_TTL_SECONDS = 180  # 3 minutes
MAX_OTP_ATTEMPTS = 5   # wrong guesses allowed before the code is thrown away


class ServiceTemporarilyUnavailable(APIException):
    status_code = 503
    default_detail = "This service is temporarily unavailable. Please try again in a few minutes."
    default_code = "service_unavailable"


class EmailNotSent(APIException):
    status_code = 503
    default_detail = "We couldn't send the verification email. Please try again in a few minutes."
    default_code = "email_not_sent"


def generate_otp(email: str) -> str:
    """6-digit code from a cryptographically secure source (random.randint is predictable)."""
    return f"{secrets.randbelow(900000) + 100000}"


def otp_matches(expected: str, submitted: str) -> bool:
    return hmac.compare_digest(str(expected), str(submitted))


# ---------------------------------------------------------
# Cache access: a Redis outage becomes a clean 503, not a 500 traceback
# ---------------------------------------------------------

def _cache_call(method, *args, **kwargs):
    try:
        return getattr(cache, method)(*args, **kwargs)
    except Exception:
        logger.exception("Cache %s failed for %s", method, args[:1])
        raise ServiceTemporarilyUnavailable(
            "Verification is temporarily unavailable. Please try again in a few minutes."
        )


def _attempts_key(purpose: str, email: str) -> str:
    return f"otp_attempts:{purpose}:{email}"


def register_failed_attempt(purpose: str, email: str) -> int:
    """Count a wrong code; returns the number of failed attempts so far."""
    key = _attempts_key(purpose, email)
    _cache_call("add", key, 0, timeout=OTP_TTL_SECONDS)
    try:
        return _cache_call("incr", key)
    except ServiceTemporarilyUnavailable:
        raise
    except ValueError:  # key expired between add and incr
        _cache_call("set", key, 1, timeout=OTP_TTL_SECONDS)
        return 1


def _reset_attempts(purpose: str, email: str) -> None:
    _cache_call("delete", _attempts_key(purpose, email))


# ---------------------------------------------------------
# Emails
# ---------------------------------------------------------

def send_otp_email(email, otp):
    """Send the code; raises EmailNotSent if delivery fails so the user isn't told to wait for nothing."""
    html_content = f"""
    <div style="font-family: -apple-system, Arial, sans-serif; max-width: 500px; margin: 0 auto;">
      <div style="background-color: #0a1f44; padding: 20px; border-radius: 8px 8px 0 0;">
        <h2 style="color: #ffffff; margin: 0; font-weight: normal;">Verify Your Email</h2>
      </div>
      <div style="background-color: #f8f9fb; padding: 24px; border-radius: 0 0 8px 8px; border: 1px solid #e5e7eb; border-top: none;">
        <p>Your verification code is:</p>
        <h1 style="color: #0a1f44; letter-spacing: 4px;">{otp}</h1>
        <p style="color: #6c757d; font-size: 13px;">This code expires in 3 minutes.</p>
      </div>
    </div>
    """
    if not send_transactional_email(email, "Your Verification Code", html_content):
        raise EmailNotSent()


def send_approval_email(email):
    """Best effort: the approval itself has already been saved, so a failed email is only logged."""
    html_content = """
    <div style="font-family: -apple-system, Arial, sans-serif; max-width: 500px; margin: 0 auto;">
      <div style="background-color: #0a1f44; padding: 20px; border-radius: 8px 8px 0 0;">
        <h2 style="color: #ffffff; margin: 0; font-weight: normal;">Account Approved</h2>
      </div>
      <div style="background-color: #f8f9fb; padding: 24px; border-radius: 0 0 8px 8px; border: 1px solid #e5e7eb; border-top: none;">
        <p>Your account has been approved. You can now log in.</p>
      </div>
    </div>
    """
    return send_transactional_email(email, "Your Account Has Been Approved", html_content)


# ---------------------------------------------------------
# Registration OTP (email verification before account creation)
# ---------------------------------------------------------

def stash_pending_registration(email: str, otp: str, data: dict) -> None:
    """
    Store OTP + registration payload together, TTL'd; nothing hits the DB yet.
    `data` must not contain a plaintext password: callers store a hash instead.
    """
    _cache_call(
        "set",
        f"pending_registration:{email}",
        json.dumps({"otp": otp, "data": data}),
        timeout=OTP_TTL_SECONDS,
    )
    _reset_attempts("register", email)


def get_pending_registration(email: str) -> dict | None:
    raw = _cache_call("get", f"pending_registration:{email}")
    return json.loads(raw) if raw else None


def clear_pending_registration(email: str) -> None:
    _cache_call("delete", f"pending_registration:{email}")
    _reset_attempts("register", email)


# ---------------------------------------------------------
# Password reset OTP
# ---------------------------------------------------------

def stash_password_reset_otp(email: str, otp: str) -> None:
    _cache_call("set", f"password_reset:{email}", otp, timeout=OTP_TTL_SECONDS)
    _reset_attempts("reset", email)


def get_password_reset_otp(email: str) -> str | None:
    return _cache_call("get", f"password_reset:{email}")


def clear_password_reset_otp(email: str) -> None:
    _cache_call("delete", f"password_reset:{email}")
    _reset_attempts("reset", email)
