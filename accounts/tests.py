from django.test import TestCase
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.management import call_command
from django.urls import reverse

from .models import Profile
from .views import create_user_groups


class CustomUserTestCase(TestCase):

    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username='testuser',
            email='testuser@t.com',
            password='tpassword',
            age=23
        )

    def test_create_user(self):
        self.assertEqual(self.user.username, 'testuser')
        self.assertEqual(self.user.email, 'testuser@t.com')
        self.assertEqual(self.user.age, 23)
        self.assertTrue(self.user.check_password('tpassword'))


class ProfileModelTest(TestCase):

    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username='testuser',
            password='testpassword'
        )

        self.profile = self.user.profile
        self.profile.date_of_birth = '2001-12-12'
        self.profile.fav_perfume = 'Sauvage'
        self.profile.save()

    def test_profile_creation(self):
        self.assertEqual(self.profile.user, self.user)
        self.assertEqual(str(self.profile.date_of_birth), '2001-12-12')
        self.assertEqual(self.profile.fav_perfume, 'Sauvage')

    def test_profile_str_representation(self):
        self.assertEqual(str(self.profile), 'testuser')


class ProfileViewsTest(TestCase):

    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username='testuser',
            password='testpassword'
        )

        self.profile = self.user.profile
        self.profile.date_of_birth = '2001-12-12'
        self.profile.fav_perfume = 'Sauvage'
        self.profile.save()

    def test_profile_page(self):
        self.client.force_login(self.user)
        response = self.client.get(
            reverse('accounts:show_profile', args=[self.profile.pk])
        )

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(
            response,
            'registration/user_profile.html'
        )

    def test_edit_profile_page(self):
        self.client.force_login(self.user)
        response = self.client.get(
            reverse('accounts:edit_profile', args=[self.profile.pk])
        )

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(
            response,
            'registration/edit_profile.html'
        )


class UserGroupsTest(TestCase):

    def test_create_customer_and_manager_groups(self):
        create_user_groups()

        self.assertTrue(Group.objects.filter(name='Customer').exists())
        self.assertTrue(Group.objects.filter(name='Manager').exists())

    def test_new_user_is_assigned_customer_group(self):
        create_user_groups()

        user = get_user_model().objects.create_user(
            username='customer_test',
            password='testpassword'
        )

        customer_group = Group.objects.get(name='Customer')
        user.groups.add(customer_group)

        self.assertIn(customer_group, user.groups.all())


class ManagerPermissionsTest(TestCase):

    def test_manager_has_required_permissions(self):
        call_command('setup_permissions')

        manager_group = Group.objects.get(name='Manager')

        required_permissions = [
            'add_perfume', 'change_perfume', 'delete_perfume', 'view_perfume',
            'add_brand', 'change_brand', 'delete_brand', 'view_brand',
            'add_category', 'change_category', 'delete_category', 'view_category',
            'add_order', 'change_order', 'delete_order', 'view_order',
            'add_orderitem', 'change_orderitem', 'delete_orderitem', 'view_orderitem',
            'add_voucher', 'change_voucher', 'delete_voucher', 'view_voucher',
        ]

        for codename in required_permissions:
            self.assertTrue(
                manager_group.permissions.filter(codename=codename).exists(),
                f'Manager is missing {codename}'
            )

class AuthenticationViewsTest(TestCase):

    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username='loginuser',
            email='loginuser@test.com',
            password='testpassword123',
            age=23
        )

    def test_signup_page_loads(self):
        response = self.client.get(reverse('accounts:signup'))

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'registration/signup.html')

    def test_signup_creates_user_and_logs_them_in(self):
        response = self.client.post(
            reverse('accounts:signup'),
            {
                'username': 'newcustomer',
                'email': 'newcustomer@test.com',
                'password1': 'StrongPassword123!',
                'password2': 'StrongPassword123!',
                'age': 21,
            }
        )

        self.assertTrue(
            get_user_model().objects.filter(username='newcustomer').exists()
        )

        new_user = get_user_model().objects.get(username='newcustomer')
        self.assertTrue(new_user.groups.filter(name='Customer').exists())
        self.assertEqual(int(self.client.session['_auth_user_id']), new_user.pk)

    def test_login_with_valid_credentials(self):
        response = self.client.post(
            reverse('login'),
            {
                'username': 'loginuser',
                'password': 'testpassword123',
            }
        )

        self.assertEqual(response.status_code, 302)
        self.assertEqual(int(self.client.session['_auth_user_id']), self.user.pk)

    def test_login_with_invalid_credentials(self):
        response = self.client.post(
            reverse('login'),
            {
                'username': 'loginuser',
                'password': 'wrongpassword',
            }
        )

        self.assertEqual(response.status_code, 200)
        self.assertNotIn('_auth_user_id', self.client.session)

    def test_logout(self):
        self.client.force_login(self.user)

        response = self.client.post(reverse('logout'))

        self.assertEqual(response.status_code, 302)
        self.assertNotIn('_auth_user_id', self.client.session)


class ProfileAccessTests(TestCase):

    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username='profileowner',
            password='testpassword'
        )

        self.profile = self.user.profile

    def test_profile_page_requires_login(self):
        response = self.client.get(
            reverse('accounts:show_profile', args=[self.profile.pk])
        )

        self.assertEqual(response.status_code, 302)

    def test_edit_profile_requires_login(self):
        response = self.client.get(
            reverse('accounts:edit_profile', args=[self.profile.pk])
        )

        self.assertEqual(response.status_code, 302)

    def test_profile_edit_saves_changes(self):
        self.client.force_login(self.user)

        response = self.client.post(
            reverse('accounts:edit_profile', args=[self.profile.pk]),
            {
                'date_of_birth': '2002-05-10',
                'fav_perfume': 'Test Perfume',
            }
        )

        self.assertEqual(response.status_code, 302)

        self.profile.refresh_from_db()
        self.assertEqual(str(self.profile.date_of_birth), '2002-05-10')
        self.assertEqual(self.profile.fav_perfume, 'Test Perfume')