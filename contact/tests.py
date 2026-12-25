from unittest import mock

from django.core.cache import caches
from django.test import override_settings
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase


@override_settings(
    EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend',
    CONTACT_FORM_RECIPIENT='team@example.com',
)
class ContactMessageTests(APITestCase):
    def setUp(self):
        self.url = reverse('contact-message')
        self.payload = {
            "name": "Ada <b>Lovelace</b>",
            "email": "ada@example.com",
            "subject": "Hello",
            "message": '<a href="https://evil.example">click</a>',
        }

    def test_message_is_sent(self):
        from django.core import mail
        response = self.client.post(self.url, self.payload, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(mail.outbox[0].to, ["team@example.com"])

    def test_visitor_html_is_escaped_in_email(self):
        from django.core import mail
        self.client.post(self.url, self.payload, format='json')
        html = mail.outbox[0].alternatives[0][0]
        self.assertNotIn('<a href="https://evil.example">', html)
        self.assertIn('&lt;a href=', html)
        self.assertNotIn('<b>Lovelace</b>', html)

    def test_email_failure_returns_503(self):
        with mock.patch("contact.views.send_transactional_email", return_value=False):
            response = self.client.post(self.url, self.payload, format='json')
        self.assertEqual(response.status_code, status.HTTP_503_SERVICE_UNAVAILABLE)

    @override_settings(AUTH_THROTTLE_ENABLED=True)
    def test_contact_form_is_rate_limited(self):
        caches["throttle"].clear()
        codes = [self.client.post(self.url, self.payload, format='json').status_code for _ in range(6)]
        self.assertEqual(codes[:5], [status.HTTP_200_OK] * 5)
        self.assertEqual(codes[5], status.HTTP_429_TOO_MANY_REQUESTS)
