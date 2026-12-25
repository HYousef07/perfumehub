from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from orders.models import Order, OrderItem

from .models import Brand, Category, Perfume


class HomepageTest(TestCase):

    def setUp(self):
        self.brand = Brand.objects.create(name='Dior')
        self.perfumes = [
            Perfume.objects.create(
                name=f'Perfume {number}',
                brand=self.brand,
                description='Fresh fragrance',
                price=Decimal('50.00') + number,
                size_ml=50,
                image='perfume_images/test.jpg',
            )
            for number in range(6)
        ]
        self.user = get_user_model().objects.create_user(
            username='hometest',
            password='testpassword123'
        )

    def buy(self, perfume, quantity, status):
        order = Order.objects.create(
            customer=self.user,
            payment_status=status
        )
        OrderItem.objects.create(
            order=order,
            perfume=perfume,
            perfume_name=perfume.name,
            quantity=quantity,
            price=perfume.price
        )

    def get_home(self):
        return self.client.get(reverse('perfumes:home'))

    def test_homepage_is_at_the_root(self):
        response = self.client.get('/')

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'perfumes/home.html')

    def test_catalogue_moved_and_is_linked(self):
        self.assertEqual(reverse('perfumes:all_products'), '/perfumes/')
        self.assertContains(self.get_home(), 'href="/perfumes/"')

    def test_shows_newest_perfumes_when_nothing_is_sold(self):
        response = self.get_home()

        self.assertEqual(
            response.context['top_perfumes'],
            self.perfumes[:1:-1]
        )
        self.assertContains(response, 'New arrivals')

    def test_bestsellers_count_only_paid_orders(self):
        self.buy(self.perfumes[0], 1, 'paid')
        self.buy(self.perfumes[1], 3, 'paid')
        self.buy(self.perfumes[2], 9, 'pending')

        response = self.get_home()

        self.assertEqual(
            response.context['top_perfumes'][:2],
            [self.perfumes[1], self.perfumes[0]]
        )
        self.assertContains(response, 'Bestsellers')

    def test_links_to_categories(self):
        category = Category.objects.create(name='Women')

        self.assertContains(
            self.get_home(),
            reverse('perfumes:products_by_category', args=[category.id])
        )

    def test_account_button_changes_when_signed_in(self):
        self.assertContains(self.get_home(), 'Create an account')

        self.client.force_login(self.user)

        self.assertContains(self.get_home(), 'View your orders')

    def add_brands(self, count):
        return [
            Perfume.objects.create(
                name=f'Bleu {number}',
                brand=Brand.objects.create(name=f'Brand {number}'),
                description='Woody fragrance',
                price=Decimal('200.00') - number,
                size_ml=50,
                image='perfume_images/test.jpg',
            )
            for number in range(count)
        ]

    def test_slideshow_has_one_perfume_per_brand(self):
        perfumes = self.add_brands(5)

        response = self.get_home()

        self.assertEqual(
            response.context['slides'],
            [perfumes[:3], perfumes[3:] + [self.perfumes[-1]]]
        )
        self.assertContains(response, 'data-bs-ride="carousel"')
        self.assertContains(response, 'Next perfumes')
        self.assertContains(response, 'data-bs-slide-to=', count=2)

    def test_half_empty_slide_is_left_out(self):
        perfumes = self.add_brands(4)

        self.assertEqual(
            self.get_home().context['slides'],
            [perfumes[:3]]
        )

    def test_arrows_are_hidden_with_one_slide(self):
        self.assertNotContains(self.get_home(), 'Next perfumes')

    def test_works_with_an_empty_shop(self):
        Perfume.objects.all().delete()

        self.assertEqual(self.get_home().status_code, 200)

    def test_unknown_page_shows_the_404_page(self):
        response = self.client.get('/no-such-page/')

        self.assertContains(response, 'Page not found', status_code=404)
        self.assertTemplateUsed(response, '404.html')
