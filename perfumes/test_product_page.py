from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from reviews.models import Review

from .models import Brand, Category, Perfume


class ProductPageTest(TestCase):

    def setUp(self):
        self.brand = Brand.objects.create(name="Dior")
        self.category = Category.objects.create(name="Men")
        self.perfume = Perfume.objects.create(
            name="Sauvage",
            brand=self.brand,
            description="Fresh and woody fragrance",
            price=Decimal("85.00"),
            rrp=Decimal("100.00"),
            size_ml=100,
            image="perfume_images/test.jpg",
        )
        self.perfume.category.add(self.category)

        User = get_user_model()
        self.user = User.objects.create_user("buyer", password="testpass123")
        self.other_user = User.objects.create_user("other", password="testpass123")

        self.url = self.perfume.get_absolute_url()
        self.review_url = reverse("reviews:submit_review", args=[self.perfume.id])

    def add_review(self, user, rating):
        return Review.objects.create(
            user=user, perfume=self.perfume, rating=rating, comment="Lovely scent"
        )

    def test_sale_price_shows_old_price_and_tag(self):
        response = self.client.get(self.url)

        self.assertContains(response, "€85.00")
        self.assertContains(response, "€100.00")
        self.assertContains(response, "sale-tag")

    def test_no_sale_tag_without_a_discount(self):
        self.perfume.rrp = None
        self.perfume.save()

        response = self.client.get(self.url)

        self.assertNotContains(response, "sale-tag")

    def test_category_links_are_shown(self):
        response = self.client.get(self.url)

        self.assertContains(
            response,
            reverse("perfumes:products_by_category", args=[self.category.id]),
        )

    def test_average_rating(self):
        self.add_review(self.user, 5)
        self.add_review(self.other_user, 4)

        response = self.client.get(self.url)

        self.assertEqual(response.context["average_rating"], 4.5)
        self.assertContains(response, "4.5 out of 5")

    def test_page_without_reviews(self):
        response = self.client.get(self.url)

        self.assertIsNone(response.context["average_rating"])
        self.assertContains(response, "No reviews have been submitted")

    def test_write_review_button_hidden_when_signed_out(self):
        response = self.client.get(self.url)

        self.assertNotContains(response, self.review_url)

    def test_write_review_button_shown_when_signed_in(self):
        self.client.force_login(self.user)

        response = self.client.get(self.url)

        self.assertContains(response, self.review_url)

    def test_write_review_button_hidden_after_reviewing(self):
        self.add_review(self.user, 5)
        self.client.force_login(self.user)

        response = self.client.get(self.url)

        self.assertTrue(response.context["has_reviewed"])
        self.assertNotContains(response, self.review_url)
