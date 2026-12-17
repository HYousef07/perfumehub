from decimal import Decimal

from django.test import TestCase
from django.urls import reverse

from cart.models import Cart, CartItem
from perfumes.models import Brand, Category, Perfume


class ShoppingCartTests(TestCase):

    def setUp(self):
        self.brand = Brand.objects.create(name='Test Brand')
        self.category = Category.objects.create(name='Test Category')

        self.perfume = Perfume.objects.create(
            name='Test Perfume',
            brand=self.brand,
            description='Test fragrance',
            price=Decimal('50.00'),
            size_ml=100
        )
        self.perfume.category.add(self.category)

        self.second_perfume = Perfume.objects.create(
            name='Second Perfume',
            brand=self.brand,
            description='Another test fragrance',
            price=Decimal('30.00'),
            size_ml=50
        )
        self.second_perfume.category.add(self.category)

        self.add_url = reverse(
            'cart:add_cart',
            args=[self.perfume.id]
        )
        self.cart_url = reverse('cart:cart_detail')
        self.remove_url = reverse(
            'cart:cart_remove',
            args=[self.perfume.id]
        )
        self.full_remove_url = reverse(
            'cart:full_remove',
            args=[self.perfume.id]
        )

    def get_cart(self):
        session_key = self.client.session.session_key
        return Cart.objects.get(cart_id=session_key)

    def test_cart_page_loads(self):
        response = self.client.get(self.cart_url)

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'cart/cart.html')

    def test_add_product_creates_cart_and_cart_item(self):
        response = self.client.post(self.add_url)

        cart = self.get_cart()
        cart_item = CartItem.objects.get(
            cart=cart,
            perfume=self.perfume
        )

        self.assertEqual(response.status_code, 302)
        self.assertEqual(cart_item.quantity, 1)

    def test_adding_same_product_increases_quantity(self):
        self.client.post(self.add_url)
        self.client.post(self.add_url)

        cart_item = CartItem.objects.get(
            cart=self.get_cart(),
            perfume=self.perfume
        )

        self.assertEqual(cart_item.quantity, 2)

    def test_adding_different_products_creates_separate_items(self):
        self.client.post(self.add_url)

        self.client.post(
            reverse('cart:add_cart', args=[self.second_perfume.id])
        )

        cart_items = CartItem.objects.filter(cart=self.get_cart())

        self.assertEqual(cart_items.count(), 2)

    def test_add_product_redirects_to_cart(self):
        response = self.client.post(self.add_url)

        self.assertRedirects(
            response,
            self.cart_url,
            fetch_redirect_response=False
        )

    def test_add_product_requires_post(self):
        response = self.client.get(self.add_url)

        self.assertEqual(response.status_code, 405)

    def test_cart_displays_correct_subtotal_and_total(self):
        self.client.post(self.add_url)
        self.client.post(self.add_url)

        response = self.client.get(self.cart_url)

        self.assertEqual(
            response.context['subtotal'],
            Decimal('100.00')
        )
        self.assertEqual(
            response.context['total'],
            Decimal('100.00')
        )
        self.assertEqual(
            response.context['discount'],
            Decimal('0.00')
        )

    def test_cart_total_calculates_multiple_products(self):
        self.client.post(self.add_url)

        self.client.post(
            reverse('cart:add_cart', args=[self.second_perfume.id])
        )

        response = self.client.get(self.cart_url)

        self.assertEqual(
            response.context['subtotal'],
            Decimal('80.00')
        )
        self.assertEqual(
            response.context['total'],
            Decimal('80.00')
        )

    def test_remove_decreases_quantity(self):
        self.client.post(self.add_url)
        self.client.post(self.add_url)

        response = self.client.post(self.remove_url)

        cart_item = CartItem.objects.get(
            cart=self.get_cart(),
            perfume=self.perfume
        )

        self.assertEqual(cart_item.quantity, 1)
        self.assertEqual(response.status_code, 302)

    def test_remove_deletes_item_when_quantity_is_one(self):
        self.client.post(self.add_url)

        self.client.post(self.remove_url)

        self.assertFalse(
            CartItem.objects.filter(
                cart=self.get_cart(),
                perfume=self.perfume
            ).exists()
        )

    def test_full_remove_deletes_entire_cart_item(self):
        self.client.post(self.add_url)
        self.client.post(self.add_url)

        response = self.client.post(self.full_remove_url)

        self.assertFalse(
            CartItem.objects.filter(
                cart=self.get_cart(),
                perfume=self.perfume
            ).exists()
        )
        self.assertEqual(response.status_code, 302)

    def test_remove_requires_post(self):
        self.client.post(self.add_url)

        response = self.client.get(self.remove_url)

        self.assertEqual(response.status_code, 405)

    def test_full_remove_requires_post(self):
        self.client.post(self.add_url)

        response = self.client.get(self.full_remove_url)

        self.assertEqual(response.status_code, 405)

    def test_cart_is_empty_for_new_session(self):
        self.client.post(self.add_url)

        second_client = self.client_class()

        response = second_client.get(self.cart_url)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.context['cart_items']), 0)

    def test_cart_item_subtotal(self):
        self.client.post(self.add_url)
        self.client.post(self.add_url)

        cart_item = CartItem.objects.get(
            cart=self.get_cart(),
            perfume=self.perfume
        )

        self.assertEqual(
            cart_item.sub_total(),
            Decimal('100.00')
        )