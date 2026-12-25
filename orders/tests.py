import stripe
from django.test import TestCase
from django.core import mail
from django.contrib.auth import get_user_model
from django.urls import reverse
from django.utils import timezone
from datetime import timedelta
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import patch
from django.contrib.messages import get_messages

from cart.models import Cart, CartItem
from perfumes.models import Perfume, Brand, Category
from orders.models import Order, OrderItem
from vouchers.models import Voucher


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

class CheckoutTests(TestCase):

    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username='checkoutuser',
            email='checkout@test.com',
            password='testpassword123'
        )

        self.brand = Brand.objects.create(name='Test Brand')
        self.category = Category.objects.create(name='Test Category')

        self.perfume = Perfume.objects.create(
            name='Test Perfume',
            brand=self.brand,
            description='Test perfume for checkout',
            price=Decimal('50.00'),
            size_ml=100
        )

        self.perfume.category.add(self.category)

        self.client.force_login(self.user)

        session = self.client.session
        cart_id = session.session_key

        self.cart = Cart.objects.create(
            cart_id=cart_id
        )

        self.cart_item = CartItem.objects.create(
            cart=self.cart,
            perfume=self.perfume,
            quantity=2,
            active=True
        )

    def test_checkout_requires_login(self):
        self.client.logout()

        response = self.client.get(reverse('orders:checkout'))

        self.assertEqual(response.status_code, 302)

    def test_checkout_redirects_when_cart_missing(self):
        Cart.objects.all().delete()

        response = self.client.get(reverse('orders:checkout'))

        self.assertRedirects(
            response,
            reverse('cart:cart_detail'),
            fetch_redirect_response=False
        )

    def test_checkout_redirects_when_cart_empty(self):
        CartItem.objects.filter(cart=self.cart).delete()

        response = self.client.get(reverse('orders:checkout'))

        self.assertRedirects(
            response,
            reverse('cart:cart_detail'),
            fetch_redirect_response=False
        )

    def test_checkout_page_displays_cart_and_total(self):
        response = self.client.get(reverse('orders:checkout'))

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'orders/checkout.html')
        self.assertEqual(response.context['total'], Decimal('100.00'))
        self.assertEqual(len(response.context['cart_items']), 1)

    @patch('orders.views.stripe.checkout.Session.create')
    def test_valid_checkout_creates_order_and_order_items(
        self,
        mock_stripe
    ):
        mock_stripe.return_value = SimpleNamespace(
            id='cs_test_checkout',
            url='https://stripe.test/checkout'
        )

        response = self.client.post(
            reverse('orders:checkout'),
            {
                'first_name': 'Test',
                'last_name': 'Customer',
                'email': 'checkout@test.com',
                'phone': '123456789',
                'billing_address': '1 Test Street',
                'billing_city': 'Dublin',
                'billing_postcode': 'D01TEST',
                'billing_country': 'Ireland',
                'shipping_address': '1 Test Street',
                'shipping_city': 'Dublin',
                'shipping_postcode': 'D01TEST',
                'shipping_country': 'Ireland',
            }
        )

        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, 'https://stripe.test/checkout')

        order = Order.objects.get(customer=self.user)

        self.assertEqual(order.total, Decimal('100.00'))
        self.assertEqual(order.payment_status, 'pending')
        self.assertEqual(order.stripe_session_id, 'cs_test_checkout')

        self.assertEqual(order.items.count(), 1)

        order_item = order.items.first()

        self.assertEqual(order_item.perfume_name, 'Test Perfume')
        self.assertEqual(order_item.quantity, 2)
        self.assertEqual(order_item.price, Decimal('50.00'))

    @patch('orders.views.stripe.checkout.Session.create')
    def test_checkout_creates_stripe_session_with_correct_items(
        self,
        mock_stripe
    ):
        mock_stripe.return_value = SimpleNamespace(
            id='cs_test_items',
            url='https://stripe.test/checkout'
        )

        self.client.post(
            reverse('orders:checkout'),
            {
                'first_name': 'Test',
                'last_name': 'Customer',
                'email': 'checkout@test.com',
                'phone': '123456789',
                'billing_address': '1 Test Street',
                'billing_city': 'Dublin',
                'billing_postcode': 'D01TEST',
                'billing_country': 'Ireland',
                'shipping_address': '1 Test Street',
                'shipping_city': 'Dublin',
                'shipping_postcode': 'D01TEST',
                'shipping_country': 'Ireland',
            }
        )

        stripe_args = mock_stripe.call_args.kwargs

        self.assertEqual(stripe_args['mode'], 'payment')
        self.assertEqual(stripe_args['line_items'][0]['quantity'], 2)
        self.assertEqual(
            stripe_args['line_items'][0]['price_data']['unit_amount'],
            5000
        )
        self.assertEqual(
            stripe_args['line_items'][0]['price_data']['currency'],
            'eur'
        )
        self.assertEqual(stripe_args['allowed_payment_method_types'], ['card'])

        # Stripe's 2026-09-30 API rejects this older name
        self.assertNotIn('payment_method_types', stripe_args)

    @patch('orders.views.stripe.checkout.Session.create')
    def test_stripe_problem_shows_a_message_and_keeps_the_cart(
        self,
        mock_stripe
    ):
        mock_stripe.side_effect = stripe.AuthenticationError('Invalid API Key')

        with self.assertLogs('orders.views', level='ERROR'):
            response = self.client.post(
                reverse('orders:checkout'),
                {
                    'first_name': 'Test',
                    'last_name': 'Customer',
                    'email': 'checkout@test.com',
                    'phone': '123456789',
                    'billing_address': '1 Test Street',
                    'billing_city': 'Dublin',
                    'billing_postcode': 'D01TEST',
                    'billing_country': 'Ireland',
                    'shipping_address': '1 Test Street',
                    'shipping_city': 'Dublin',
                    'shipping_postcode': 'D01TEST',
                    'shipping_country': 'Ireland',
                },
                follow=True
            )

        self.assertRedirects(response, reverse('orders:checkout'))
        self.assertContains(response, 'You have not been charged')
        self.assertEqual(len(response.context['cart_items']), 1)
        self.assertEqual(
            Order.objects.get(customer=self.user).payment_status,
            'failed'
        )


class OrderHistoryAndDetailsTests(TestCase):

    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username='ordertestuser',
            email='order@test.com',
            password='testpassword123'
        )

        self.other_user = get_user_model().objects.create_user(
            username='otheruser',
            email='other@test.com',
            password='testpassword123'
        )

        self.order = Order.objects.create(
            customer=self.user,
            first_name='Test',
            last_name='Customer',
            email='order@test.com',
            phone='123456789',
            billing_address='1 Test Street',
            billing_city='Dublin',
            billing_postcode='D01TEST',
            billing_country='Ireland',
            shipping_address='1 Test Street',
            shipping_city='Dublin',
            shipping_postcode='D01TEST',
            shipping_country='Ireland',
            total=Decimal('100.00'),
            payment_status='paid'
        )

        OrderItem.objects.create(
            order=self.order,
            perfume=None,
            perfume_name='Test Perfume',
            quantity=2,
            price=Decimal('50.00')
        )

        self.client.force_login(self.user)

    def test_order_history_displays_users_orders(self):
        response = self.client.get(
            reverse('orders:order_history')
        )

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(
            response,
            'orders/order_history.html'
        )
        self.assertContains(
            response,
            str(self.order.order_number)
        )

    def test_order_history_only_shows_current_users_orders(self):
        other_order = Order.objects.create(
            customer=self.other_user,
            first_name='Other',
            last_name='Customer',
            email='other@test.com',
            phone='123456789',
            billing_address='2 Other Street',
            billing_city='Cork',
            billing_postcode='T12TEST',
            billing_country='Ireland',
            shipping_address='2 Other Street',
            shipping_city='Cork',
            shipping_postcode='T12TEST',
            shipping_country='Ireland',
            total=Decimal('50.00')
        )

        response = self.client.get(
            reverse('orders:order_history')
        )

        self.assertContains(
            response,
            str(self.order.order_number)
        )
        self.assertNotContains(
            response,
            str(other_order.order_number)
        )

    def test_order_details_displays_correct_order(self):
        response = self.client.get(
            reverse(
                'orders:order_details',
                kwargs={
                    'order_number': self.order.order_number
                }
            )
        )

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(
            response,
            'orders/order_details.html'
        )
        self.assertEqual(
            response.context['order'],
            self.order
        )

    def test_user_cannot_view_another_users_order(self):
        other_order = Order.objects.create(
            customer=self.other_user,
            first_name='Other',
            last_name='Customer',
            email='other@test.com',
            phone='123456789',
            billing_address='2 Other Street',
            billing_city='Cork',
            billing_postcode='T12TEST',
            billing_country='Ireland',
            shipping_address='2 Other Street',
            shipping_city='Cork',
            shipping_postcode='T12TEST',
            shipping_country='Ireland',
            total=Decimal('50.00')
        )

        response = self.client.get(
            reverse(
                'orders:order_details',
                kwargs={
                    'order_number': other_order.order_number
                }
            )
        )

        self.assertEqual(response.status_code, 404)

    def test_order_confirmation_displays_correct_order(self):
        response = self.client.get(
            reverse(
                'orders:order_confirmation',
                kwargs={
                    'order_number': self.order.order_number
                }
            )
        )

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(
            response,
            'orders/order_confirmation.html'
        )
        self.assertEqual(
            response.context['order'],
            self.order
        )

    def test_user_cannot_view_another_users_confirmation(self):
        other_order = Order.objects.create(
            customer=self.other_user,
            first_name='Other',
            last_name='Customer',
            email='other@test.com',
            phone='123456789',
            billing_address='2 Other Street',
            billing_city='Cork',
            billing_postcode='T12TEST',
            billing_country='Ireland',
            shipping_address='2 Other Street',
            shipping_city='Cork',
            shipping_postcode='T12TEST',
            shipping_country='Ireland',
            total=Decimal('50.00')
        )

        response = self.client.get(
            reverse(
                'orders:order_confirmation',
                kwargs={
                    'order_number': other_order.order_number
                }
            )
        )

        self.assertEqual(response.status_code, 404)
        
class VoucherTests(TestCase):

    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username='voucheruser',
            email='voucher@test.com',
            password='testpassword123'
        )

        self.brand = Brand.objects.create(name='Voucher Brand')
        self.category = Category.objects.create(name='Voucher Category')

        self.perfume = Perfume.objects.create(
            name='Voucher Perfume',
            brand=self.brand,
            description='Perfume for voucher testing',
            price=Decimal('100.00'),
            size_ml=100
        )

        self.perfume.category.add(self.category)

        self.client.force_login(self.user)

        session = self.client.session
        self.cart = Cart.objects.create(
            cart_id=session.session_key
        )

        CartItem.objects.create(
            cart=self.cart,
            perfume=self.perfume,
            quantity=1,
            active=True
        )

        self.voucher = Voucher.objects.create(
            code='SAVE10',
            valid_from=timezone.now() - timedelta(days=1),
            valid_to=timezone.now() + timedelta(days=1),
            discount_amount=Decimal('10.00'),
            active=True
        )

    def test_valid_voucher_is_applied(self):
        response = self.client.post(
            reverse('orders:checkout'),
            {
                'apply_voucher': '1',
                'voucher_code': 'SAVE10'
            }
        )

        self.assertRedirects(
            response,
            reverse('orders:checkout')
        )

        self.assertEqual(
            self.client.session.get('voucher_id'),
            self.voucher.id
        )

    def test_voucher_code_is_case_insensitive(self):
        self.client.post(
            reverse('orders:checkout'),
            {
                'apply_voucher': '1',
                'voucher_code': 'save10'
            }
        )

        self.assertEqual(
            self.client.session.get('voucher_id'),
            self.voucher.id
        )

    def test_invalid_voucher_is_rejected(self):
        self.client.post(
            reverse('orders:checkout'),
            {
                'apply_voucher': '1',
                'voucher_code': 'INVALID'
            }
        )

        self.assertNotIn(
            'voucher_id',
            self.client.session
        )

    def test_inactive_voucher_is_rejected(self):
        self.voucher.active = False
        self.voucher.save()

        self.client.post(
            reverse('orders:checkout'),
            {
                'apply_voucher': '1',
                'voucher_code': 'SAVE10'
            }
        )

        self.assertNotIn(
            'voucher_id',
            self.client.session
        )

    def test_expired_voucher_is_rejected(self):
        self.voucher.valid_to = (
            timezone.now() - timedelta(days=1)
        )
        self.voucher.save()

        self.client.post(
            reverse('orders:checkout'),
            {
                'apply_voucher': '1',
                'voucher_code': 'SAVE10'
            }
        )

        self.assertNotIn(
            'voucher_id',
            self.client.session
        )

    def test_voucher_discount_is_calculated_correctly(self):
        self.client.post(
            reverse('orders:checkout'),
            {
                'apply_voucher': '1',
                'voucher_code': 'SAVE10'
            }
        )

        response = self.client.get(
            reverse('orders:checkout')
        )

        self.assertEqual(
            response.context['discount'],
            Decimal('10.00')
        )

        self.assertEqual(
            response.context['total'],
            Decimal('90.00')
        )

    def test_checkout_without_voucher_has_no_discount(self):
        response = self.client.get(
            reverse('orders:checkout')
        )

        self.assertEqual(
            response.context['discount'],
            Decimal('0.00')
        )

        self.assertEqual(
            response.context['total'],
            Decimal('100.00')
        )
        
class StripePaymentTesting(CheckoutTests):

    @patch('orders.views.stripe.checkout.Session.retrieve')
    def test_paid_stripe_session_marks_order_as_paid(
        self, mock_retrieve
    ):
        mock_retrieve.return_value = SimpleNamespace(
            payment_status='paid'
        )

        order = Order.objects.create(
            customer=self.user,
            first_name='Test',
            last_name='Customer',
            email='checkout@test.com',
            phone='123456789',
            billing_address='1 Test Street',
            billing_city='Dublin',
            billing_postcode='D01TEST',
            billing_country='Ireland',
            shipping_address='1 Test Street',
            shipping_city='Dublin',
            shipping_postcode='D01TEST',
            shipping_country='Ireland',
            total=Decimal('100.00'),
            payment_status='pending',
            stripe_session_id='paid_session'
        )

        response = self.client.get(
            reverse('orders:payment_success'),
            {'session_id': 'paid_session'}
        )

        order.refresh_from_db()

        self.assertEqual(order.payment_status, 'paid')
        self.assertRedirects(
            response,
            reverse(
                'orders:order_confirmation',
                kwargs={'order_number': order.order_number}
            ),
            fetch_redirect_response=False
        )

    @patch('orders.views.stripe.checkout.Session.retrieve')
    def test_unpaid_stripe_session_redirects_to_payment_cancel(
        self, mock_retrieve
    ):
        mock_retrieve.return_value = SimpleNamespace(
            payment_status='unpaid'
        )

        order = Order.objects.create(
            customer=self.user,
            first_name='Test',
            last_name='Customer',
            email='checkout@test.com',
            phone='123456789',
            billing_address='1 Test Street',
            billing_city='Dublin',
            billing_postcode='D01TEST',
            billing_country='Ireland',
            shipping_address='1 Test Street',
            shipping_city='Dublin',
            shipping_postcode='D01TEST',
            shipping_country='Ireland',
            total=Decimal('100.00'),
            payment_status='pending',
            stripe_session_id='unpaid_session'
        )

        response = self.client.get(
            reverse('orders:payment_success'),
            {'session_id': 'unpaid_session'}
        )

        order.refresh_from_db()

        self.assertEqual(order.payment_status, 'pending')
        self.assertRedirects(
            response,
            reverse(
                'orders:payment_cancel',
                kwargs={'order_number': order.order_number}
            ),
            fetch_redirect_response=False
        )

    def test_payment_success_without_session_id_redirects_to_cart(self):
        response = self.client.get(
            reverse('orders:payment_success')
        )

        self.assertRedirects(
            response,
            reverse('cart:cart_detail'),
            fetch_redirect_response=False
        )

    def test_payment_cancel_marks_pending_order_as_failed(self):
        order = Order.objects.create(
            customer=self.user,
            first_name='Test',
            last_name='Customer',
            email='checkout@test.com',
            phone='123456789',
            billing_address='1 Test Street',
            billing_city='Dublin',
            billing_postcode='D01TEST',
            billing_country='Ireland',
            shipping_address='1 Test Street',
            shipping_city='Dublin',
            shipping_postcode='D01TEST',
            shipping_country='Ireland',
            total=Decimal('100.00'),
            payment_status='pending'
        )

        response = self.client.get(
            reverse(
                'orders:payment_cancel',
                kwargs={'order_number': order.order_number}
            )
        )

        order.refresh_from_db()

        self.assertEqual(order.payment_status, 'failed')
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(
            response, 'orders/payment_failed.html'
        )

    def test_cancelled_payment_does_not_change_paid_order(self):
        order = Order.objects.create(
            customer=self.user,
            first_name='Test',
            last_name='Customer',
            email='checkout@test.com',
            phone='123456789',
            billing_address='1 Test Street',
            billing_city='Dublin',
            billing_postcode='D01TEST',
            billing_country='Ireland',
            shipping_address='1 Test Street',
            shipping_city='Dublin',
            shipping_postcode='D01TEST',
            shipping_country='Ireland',
            total=Decimal('100.00'),
            payment_status='paid'
        )

        self.client.get(
            reverse(
                'orders:payment_cancel',
                kwargs={'order_number': order.order_number}
            )
        )

        order.refresh_from_db()

        self.assertEqual(order.payment_status, 'paid')