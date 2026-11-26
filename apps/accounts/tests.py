from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse


class ProfilePageTests(TestCase):
    def test_authenticated_profile_page_loads(self):
        user = get_user_model().objects.create_user(
            username='profile-test',
            password='test-password',
        )
        self.client.force_login(user)

        response = self.client.get(reverse('accounts:profile'))

        self.assertEqual(response.status_code, 200)


class AuthenticationPageTests(TestCase):
    def test_logout_redirects_to_loadable_login_page(self):
        user = get_user_model().objects.create_user(
            username='logout-test',
            password='test-password',
        )
        self.client.force_login(user)

        response = self.client.post(reverse('accounts:logout'), follow=True)

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'login.html')
