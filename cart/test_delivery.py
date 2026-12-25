from decimal import Decimal

from django.test import TestCase, override_settings
from django.urls import reverse

from perfumes.models import Brand, Perfume

from .delivery import get_delivery_progress


@override_settings(FREE_DELIVERY_THRESHOLD=50)
class FreeDeliveryTest(TestCase):

    def setUp(self):
        self.perfume = Perfume.objects.create(
            name='Sauvage',
            brand=Brand.objects.create(name='Dior'),
            description='Fresh fragrance',
            price=Decimal('20.00'),
            size_ml=50,
            image='perfume_images/test.jpg',
        )

    def test_progress_below_the_threshold(self):
        progress = get_delivery_progress(Decimal('20.00'))

        self.assertEqual(progress['free_delivery_remaining'], Decimal('30.00'))
        self.assertEqual(progress['free_delivery_percent'], 40)

    def test_progress_at_and_above_the_threshold(self):
        for total in ('50.00', '80.00'):
            progress = get_delivery_progress(Decimal(total))

            self.assertEqual(progress['free_delivery_remaining'], 0)
            self.assertEqual(progress['free_delivery_percent'], 100)

    def test_cart_shows_what_is_left_to_spend(self):
        self.client.post(reverse('cart:add_cart', args=[self.perfume.id]))

        response = self.client.get(reverse('cart:cart_detail'))

        self.assertContains(response, 'Spend €30.00 more for free delivery')

    @override_settings(FREE_DELIVERY_THRESHOLD=15)
    def test_amount_comes_from_the_setting(self):
        self.client.post(reverse('cart:add_cart', args=[self.perfume.id]))

        response = self.client.get(reverse('cart:cart_detail'))

        self.assertContains(response, 'You have free delivery')
        self.assertContains(response, 'delivery over €15')
