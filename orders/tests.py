from types import SimpleNamespace
from unittest.mock import patch
from decimal import Decimal

from django.test import TestCase
from django.contrib.auth import get_user_model
from django.core import mail
from django.urls import reverse

from orders.models import Order, OrderItem


class OrderConfirmationEmailTest(TestCase):

    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username='emailtest',
            email='customer@test.com',
            password='testpassword'
        )

        self.order = Order.objects.create(
            customer=self.user,
            first_name='Test',
            last_name='Customer',
            email='customer@test.com',
            phone='123456789',
            billing_address='1 Test Street',
            billing_city='Dublin',
            billing_postcode='D01TEST',
            billing_country='Ireland',
            shipping_address='1 Test Street',
            shipping_city='Dublin',
            shipping_postcode='D01TEST',
            shipping_country='Ireland',
            total=Decimal('50.00'),
            payment_status='paid'
        )

        OrderItem.objects.create(
            order=self.order,
            perfume=None,
            perfume_name='Test Perfume',
            quantity=2,
            price=Decimal('25.00')
        )

    def test_confirmation_email_is_sent(self):
        from orders.views import send_order_confirmation_email

        send_order_confirmation_email(self.order)

        self.assertEqual(len(mail.outbox), 1)

    def test_confirmation_email_has_correct_recipient(self):
        from orders.views import send_order_confirmation_email

        send_order_confirmation_email(self.order)

        self.assertEqual(
            mail.outbox[0].to,
            ['customer@test.com']
        )

    def test_confirmation_email_contains_order_details(self):
        from orders.views import send_order_confirmation_email

        send_order_confirmation_email(self.order)

        email = mail.outbox[0]

        self.assertIn(str(self.order.order_number), email.subject)
        self.assertIn('Test Perfume', email.body)
        self.assertIn('Test', email.body)
        self.assertIn('Dublin', email.body)

    @patch('orders.views.stripe.checkout.Session.retrieve')
    def test_payment_success_sends_confirmation_email(self, mock_retrieve):
        mock_retrieve.return_value = SimpleNamespace(
            payment_status='paid'
        )

        self.order.stripe_session_id = 'test_session_123'
        self.order.save()

        self.client.force_login(self.user)

        response = self.client.get(
            reverse('orders:payment_success'),
            {'session_id': 'test_session_123'}
        )

        self.order.refresh_from_db()

        self.assertEqual(response.status_code, 302)
        self.assertEqual(self.order.payment_status, 'paid')
        self.assertTrue(self.order.confirmation_email_sent)
        self.assertEqual(len(mail.outbox), 1)

    @patch('orders.views.stripe.checkout.Session.retrieve')
    def test_confirmation_email_is_not_sent_twice(self, mock_retrieve):
        mock_retrieve.return_value = SimpleNamespace(
            payment_status='paid'
        )

        self.order.stripe_session_id = 'test_session_123'
        self.order.payment_status = 'paid'
        self.order.confirmation_email_sent = True
        self.order.save()

        self.client.force_login(self.user)

        self.client.get(
            reverse('orders:payment_success'),
            {'session_id': 'test_session_123'}
        )

        self.assertEqual(len(mail.outbox), 0)