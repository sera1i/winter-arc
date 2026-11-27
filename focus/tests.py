from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth import get_user_model

User = get_user_model()


class FocusModeTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(
            username='testwarrior',
            email='testwarrior@example.com',
            password='testpassword123'
        )

    def test_focus_url_reverse_and_status(self):
        # Reverse resolution
        url = reverse('focus:index')
        self.assertEqual(url, '/focus/')
        
        url_alias = reverse('focus:focus')
        self.assertEqual(url_alias, '/focus/')

        # Anonymous user is redirected to login
        anon_response = self.client.get(url)
        self.assertEqual(anon_response.status_code, 302)
        self.assertIn('/accounts/login/', anon_response.url)

        # Authenticated status 200 and template
        self.client.force_login(self.user)
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'focus/index.html')

    def test_focus_standalone_structure(self):
        self.client.force_login(self.user)
        response = self.client.get(reverse('focus:index'))
        content = response.content.decode('utf-8')

        # Static assets
        self.assertIn('focus/css/focus', content)
        self.assertIn('focus/js/focus', content)

        # Core DOM elements
        self.assertIn('id="rain"', content)
        self.assertIn('id="stage"', content)
        self.assertIn('id="mainClock"', content)
        self.assertIn('id="ampm"', content)
        self.assertIn('id="timer"', content)
        self.assertIn('id="cd"', content)
        self.assertIn('id="go"', content)
        self.assertIn('id="plus"', content)
        self.assertIn('id="minus"', content)
        self.assertIn('id="reset"', content)
        self.assertIn('id="fullscreen-btn"', content)

        # Sidebar navigation back to dashboard
        self.assertIn(f'href="{reverse("dashboard")}"', content)

        # Standalone content: No global public navbar/footer or oaths
        self.assertNotIn('id="global-navbar"', content)
        self.assertNotIn('Take the Oath', content)

    def test_navbar_focus_mode_integration(self):
        self.client.login(username='testwarrior', password='testpassword123')
        response = self.client.get(reverse('dashboard'))
        self.assertEqual(response.status_code, 200)
        content = response.content.decode('utf-8')

        # Focus Mode links in desktop and mobile menu
        focus_url = reverse('focus:index')
        self.assertIn(f'href="{focus_url}"', content)
        self.assertIn('Focus Mode', content)

    def test_profile_backend_preserved(self):
        profile_url = reverse('profile')
        self.assertEqual(profile_url, '/accounts/profile/')
        self.client.login(username='testwarrior', password='testpassword123')
        response = self.client.get(profile_url)
        self.assertEqual(response.status_code, 200)
