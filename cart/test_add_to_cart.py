from decimal import Decimal

from django.test import TestCase
from django.urls import reverse

from perfumes.models import Brand, Perfume


class AddToCartWithoutReloadTest(TestCase):

    def setUp(self):
        perfume = Perfume.objects.create(
            name='Sauvage',
            brand=Brand.objects.create(name='Dior'),
            description='Fresh fragrance',
            price=Decimal('20.00'),
            size_ml=50,
            image='perfume_images/test.jpg',
        )
        self.url = reverse('cart:add_cart', args=[perfume.id])
        self.product_url = perfume.get_absolute_url()

    def test_json_request_returns_the_new_count(self):
        self.client.post(self.url)

        response = self.client.post(
            self.url,
            headers={'accept': 'application/json'}
        )

        self.assertEqual(response.json(), {
            'message': 'Sauvage added to cart',
            'cart_item_count': 2,
        })

    def test_normal_request_still_opens_the_cart(self):
        self.assertRedirects(
            self.client.post(self.url),
            reverse('cart:cart_detail')
        )

    def test_get_request_is_refused(self):
        response = self.client.get(
            self.url,
            headers={'accept': 'application/json'}
        )

        self.assertEqual(response.status_code, 405)

    def test_product_page_marks_its_add_to_cart_forms(self):
        response = self.client.get(self.product_url)

        self.assertContains(response, 'data-add-to-cart', count=2)
