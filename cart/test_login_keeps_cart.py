from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from perfumes.models import Brand, Perfume


class CartAfterLoginTest(TestCase):

    def setUp(self):
        self.perfume = Perfume.objects.create(
            name='Sauvage',
            brand=Brand.objects.create(name='Dior'),
            description='Fresh fragrance',
            price=Decimal('95.00'),
            size_ml=60,
            image='perfume_images/test.jpg',
        )
        get_user_model().objects.create_user(
            username='carttest',
            password='testpassword123'
        )
        self.client.post(reverse('cart:add_cart', args=[self.perfume.id]))

    def log_in(self):
        return self.client.post(reverse('login'), {
            'username': 'carttest',
            'password': 'testpassword123',
        })

    def test_cart_is_kept_after_logging_in(self):
        self.assertEqual(self.log_in().status_code, 302)

        response = self.client.get(reverse('cart:cart_detail'))

        self.assertContains(response, 'Sauvage')
        self.assertEqual(response.context['cart_item_count'], 1)

        checkout = self.client.get(reverse('orders:checkout'))

        self.assertEqual(len(checkout.context['cart_items']), 1)

    def test_cart_is_empty_after_logging_out(self):
        self.log_in()
        self.client.post(reverse('logout'))

        response = self.client.get(reverse('cart:cart_detail'))

        self.assertNotContains(response, 'Sauvage')
        self.assertEqual(response.context['cart_item_count'], 0)
