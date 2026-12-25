from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse


class StyledFormsTest(TestCase):

    def setUp(self):
        User = get_user_model()
        self.user = User.objects.create_user('buyer', password='testpass123')
        self.other_user = User.objects.create_user('other', password='testpass123')

    def test_login_fields_are_styled_and_labelled(self):
        response = self.client.get(reverse('login'))

        for field in response.context['form']:
            self.assertEqual(field.field.widget.attrs['class'], 'form-control')

        self.assertContains(response, 'for="id_username"')
        self.assertContains(response, 'for="id_password"')

    def test_wrong_password_shows_an_error(self):
        response = self.client.post(
            reverse('login'),
            {'username': 'buyer', 'password': 'wrong'}
        )

        self.assertContains(response, 'alert-danger')

    def test_signup_error_is_linked_to_its_field(self):
        response = self.client.post(
            reverse('accounts:signup'),
            {'username': 'buyer'}
        )

        self.assertContains(response, 'id="id_username_error"')
        self.assertContains(response, 'aria-invalid="true"')
        self.assertIn(
            'id_username_error',
            response.context['form']['username'].build_widget_attrs({})[
                'aria-describedby'
            ]
        )

    def test_edit_profile_uses_a_date_picker(self):
        self.client.force_login(self.user)

        response = self.client.get(
            reverse('accounts:edit_profile', args=[self.user.profile.pk])
        )

        self.assertContains(response, 'type="date"')

    def test_cannot_edit_another_users_profile(self):
        self.client.force_login(self.user)

        response = self.client.post(
            reverse('accounts:edit_profile', args=[self.other_user.profile.pk]),
            {'fav_perfume': 'Changed'}
        )

        self.assertEqual(response.status_code, 404)
        self.other_user.profile.refresh_from_db()
        self.assertEqual(self.other_user.profile.fav_perfume, '')
