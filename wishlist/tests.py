from decimal import Decimal

from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.urls import reverse

from perfumes.models import Brand, Perfume

from .models import WishlistItem


class WishlistTest(TestCase):

    def setUp(self):
        User = get_user_model()
        self.user = User.objects.create_user(username='saver', password='testpassword123')
        self.other_user = User.objects.create_user(username='other', password='testpassword123')

        brand = Brand.objects.create(name='Dior')
        self.sauvage, self.homme = [
            Perfume.objects.create(
                name=name,
                brand=brand,
                description='Fresh fragrance',
                price=Decimal('50.00'),
                size_ml=50,
                image='perfume_images/test.jpg',
            )
            for name in ('Sauvage', 'Dior Homme')
        ]
        self.toggle_url = reverse('wishlist:toggle', args=[self.sauvage.id])
        self.client.force_login(self.user)

    def toggle(self, **data):
        return self.client.post(self.toggle_url, data)

    def toggle_json(self):
        return self.client.post(self.toggle_url, headers={'accept': 'application/json'})

    def test_toggle_saves_then_removes(self):
        self.assertEqual(self.toggle_json().json(), {'saved': True})
        self.assertEqual(self.user.wishlist_items.get().perfume, self.sauvage)

        self.assertEqual(self.toggle_json().json(), {'saved': False})
        self.assertFalse(self.user.wishlist_items.exists())

    def test_same_perfume_cannot_be_saved_twice(self):
        self.toggle()

        with self.assertRaises(IntegrityError), transaction.atomic():
            WishlistItem.objects.create(user=self.user, perfume=self.sauvage)

    def test_normal_request_goes_back_to_the_same_page(self):
        self.assertRedirects(self.toggle(next='/perfumes/?q=Dior'), '/perfumes/?q=Dior')

    def test_other_websites_are_not_followed(self):
        self.assertRedirects(
            self.toggle(next='https://example.com/'),
            self.sauvage.get_absolute_url()
        )

    def test_get_request_is_refused(self):
        self.assertEqual(self.client.get(self.toggle_url).status_code, 405)

    def test_signed_out_visitors_are_sent_to_sign_in(self):
        self.client.logout()

        self.assertRedirects(
            self.toggle(),
            f"{reverse('login')}?next={self.sauvage.get_absolute_url()}"
        )
        self.assertEqual(self.client.get(reverse('wishlist:wishlist')).status_code, 302)
        self.assertFalse(WishlistItem.objects.exists())

    def test_page_shows_only_your_own_perfumes(self):
        WishlistItem.objects.create(user=self.user, perfume=self.sauvage)
        WishlistItem.objects.create(user=self.other_user, perfume=self.homme)

        response = self.client.get(reverse('wishlist:wishlist'))

        self.assertEqual(response.context['perfumes'], [self.sauvage])

    def test_empty_page(self):
        self.assertContains(
            self.client.get(reverse('wishlist:wishlist')),
            'saved any perfumes yet'
        )

    def test_heart_is_full_only_for_saved_perfumes(self):
        self.toggle()

        response = self.client.get(reverse('perfumes:all_products'))

        self.assertContains(response, 'aria-pressed="true"', count=1)
        self.assertContains(response, 'aria-pressed="false"', count=1)

    def test_signed_out_heart_links_to_sign_in(self):
        self.client.logout()

        response = self.client.get(self.sauvage.get_absolute_url())

        self.assertContains(response, 'Sign in to save Sauvage')
