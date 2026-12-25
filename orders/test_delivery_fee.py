from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core import mail
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from cart.models import CartItem
from orders.models import Order
from orders.views import send_order_confirmation_email
from perfumes.models import Brand, Perfume
from vouchers.models import Voucher

ADDRESS = {
    'first_name': 'Test',
    'last_name': 'Customer',
    'email': 'customer@test.com',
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


@override_settings(FREE_DELIVERY_THRESHOLD=50, DELIVERY_FEE='4.99')
class DeliveryFeeTest(TestCase):

    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username='deliverytest',
            password='testpassword123'
        )
        self.client.force_login(self.user)

        self.perfume = Perfume.objects.create(
            name='Sauvage',
            brand=Brand.objects.create(name='Dior'),
            description='Fresh fragrance',
            price=Decimal('25.00'),
            size_ml=50,
            image='perfume_images/test.jpg',
        )
        self.client.post(reverse('cart:add_cart', args=[self.perfume.id]))

    def place_order(self):
        with patch('orders.views.stripe.checkout.Session.create') as create:
            create.return_value = SimpleNamespace(
                id='cs_test_delivery',
                url='https://stripe.test/checkout'
            )
            self.client.post(reverse('orders:checkout'), ADDRESS)

        shipping = create.call_args.kwargs['shipping_options'][0]
        amount = shipping['shipping_rate_data']['fixed_amount']['amount']

        return Order.objects.get(), amount

    def test_cart_and_checkout_add_the_fee(self):
        for name in ('cart:cart_detail', 'orders:checkout'):
            response = self.client.get(reverse(name))

            self.assertEqual(response.context['total'], Decimal('29.99'))
            self.assertContains(response, '€4.99')

    def test_order_and_payment_include_the_fee(self):
        order, amount = self.place_order()

        self.assertEqual(order.delivery_fee, Decimal('4.99'))
        self.assertEqual(order.total, Decimal('29.99'))
        self.assertEqual(amount, 499)

    def test_delivery_is_free_at_the_threshold(self):
        CartItem.objects.update(quantity=2)

        order, amount = self.place_order()

        self.assertEqual(order.delivery_fee, 0)
        self.assertEqual(order.total, Decimal('50.00'))
        self.assertEqual(amount, 0)

    def test_voucher_does_not_discount_the_fee(self):
        voucher = Voucher.objects.create(
            code='TEN',
            valid_from=timezone.now() - timezone.timedelta(days=1),
            valid_to=timezone.now() + timezone.timedelta(days=1),
            discount_amount=Decimal('10.00'),
        )
        session = self.client.session
        session['voucher_id'] = voucher.id
        session.save()

        with patch('orders.views.stripe.Coupon.create') as coupon:
            coupon.return_value = SimpleNamespace(id='coupon_test')
            order, amount = self.place_order()

        self.assertEqual(order.total, Decimal('27.49'))
        self.assertEqual(amount, 499)

    def test_empty_cart_has_no_fee(self):
        CartItem.objects.all().delete()

        response = self.client.get(reverse('cart:cart_detail'))

        self.assertEqual(response.context['total'], 0)

    def test_order_page_and_email_show_the_fee(self):
        order, _ = self.place_order()

        response = self.client.get(
            reverse('orders:order_details', args=[order.order_number])
        )
        send_order_confirmation_email(order)

        self.assertContains(response, '€4.99')
        self.assertIn('Delivery: €4.99', mail.outbox[0].body)
