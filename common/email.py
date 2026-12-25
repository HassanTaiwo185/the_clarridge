import logging

from django.conf import settings
from django.core.mail import EmailMultiAlternatives

logger = logging.getLogger(__name__)


def send_transactional_email(to_email, subject, html_content, reply_to_email=None, reply_to_name=None):
    """
    Send an email and return True on success, False on any failure. Never raises.

    Uses the Brevo HTTP API when BREVO_API_KEY is set (production). Without a key
    (local development, tests) it falls back to Django's own email backend, so
    emails land in the console or in mail.outbox instead of failing.
    """
    if not settings.BREVO_API_KEY:
        return _send_with_django(to_email, subject, html_content, reply_to_email)

    try:
        import sib_api_v3_sdk

        configuration = sib_api_v3_sdk.Configuration()
        configuration.api_key['api-key'] = settings.BREVO_API_KEY
        api_instance = sib_api_v3_sdk.TransactionalEmailsApi(sib_api_v3_sdk.ApiClient(configuration))

        send_smtp_email = sib_api_v3_sdk.SendSmtpEmail(
            to=[{"email": to_email}],
            sender={"email": settings.DEFAULT_FROM_EMAIL, "name": "The Clarridge"},
            subject=subject,
            html_content=html_content,
            reply_to={
                "email": reply_to_email or settings.DEFAULT_FROM_EMAIL,
                "name": reply_to_name or "The Clarridge",
            },
        )
        api_instance.send_transac_email(send_smtp_email)
        return True
    except Exception:
        # Covers Brevo API errors *and* network failures (urllib3 errors are not ApiException).
        logger.exception("Failed to send email %r to %s via Brevo", subject, to_email)
        return False


def _send_with_django(to_email, subject, html_content, reply_to_email=None):
    try:
        message = EmailMultiAlternatives(
            subject=subject,
            body="This message requires an HTML-capable email client.",
            from_email=settings.DEFAULT_FROM_EMAIL,
            to=[to_email],
            reply_to=[reply_to_email] if reply_to_email else None,
        )
        message.attach_alternative(html_content, "text/html")
        message.send()
        return True
    except Exception:
        logger.exception("Failed to send email %r to %s", subject, to_email)
        return False
