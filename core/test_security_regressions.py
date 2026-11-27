from datetime import date, timedelta
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client, TestCase
from django.urls import reverse
from rest_framework.test import APIClient

from accounts.forms import ProfileUpdateForm
from arcs.forms import ArcForm
from arcs.models import Arc
from arcs.preset_services import validate_blueprint_draft
from gamification.models import XPEvent
from goals.models import Goal
from habits.models import Habit
from notifications.models import Notification
from tasks.models import Task

User = get_user_model()


class SecurityRegressionTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='sec_u1', password='StrongPassword123!')
        self.other = User.objects.create_user(username='sec_u2', password='StrongPassword123!')
        self.arc = Arc.objects.create(
            user=self.user,
            name='Security Arc',
            objective='Harden all endpoints',
            start_date=date(2026, 1, 1),
            end_date=date(2026, 3, 1),
            status='ACTIVE',
            is_primary=True,
        )
        self.goal = Goal.objects.create(user=self.user, arc=self.arc, title='Goal 1')
        self.task = Task.objects.create(user=self.user, goal=self.goal, title='Task 1')
        self.habit = Habit.objects.create(user=self.user, name='Habit 1', active_from=date(2026, 1, 1))
        self.notif = Notification.objects.create(user=self.user, title='Notice', message='Msg')

        self.client = Client()
        self.client.force_login(self.user)
        self.other_client = Client()
        self.other_client.force_login(self.other)
        self.anon_client = Client()

    def test_open_redirects_blocked(self):
        evil = 'https://evil.example/phish'
        endpoints = [
            reverse('tasks:complete', args=[self.task.pk]),
            reverse('tasks:uncomplete', args=[self.task.pk]),
            reverse('arcs:pause', args=[self.arc.pk]),
            reverse('arcs:resume', args=[self.arc.pk]),
            reverse('arcs:make_primary', args=[self.arc.pk]),
            reverse('goals:complete', args=[self.goal.pk]),
            reverse('habits:complete', args=[self.habit.pk]),
            reverse('notifications:mark_read', args=[self.notif.pk]),
            reverse('notifications:mark_all_read'),
        ]
        for url in endpoints:
            with self.subTest(url=url):
                resp = self.client.post(url, {'next': evil}, HTTP_REFERER=evil)
                self.assertEqual(resp.status_code, 302)
                self.assertFalse(resp['Location'].startswith('https://evil.example'))

    def test_wildcard_paas_hosts_rejected(self):
        for host in ['attacker.up.railway.app', 'attacker.onrender.com']:
            with self.subTest(host=host):
                resp = self.anon_client.get('/accounts/login/', HTTP_HOST=host)
                self.assertEqual(resp.status_code, 400)

    def test_focus_requires_auth_and_has_noindex(self):
        anon_resp = self.anon_client.get(reverse('focus:index'))
        self.assertEqual(anon_resp.status_code, 302)
        self.assertIn('/accounts/login/', anon_resp['Location'])

        auth_resp = self.client.get(reverse('focus:index'))
        self.assertEqual(auth_resp.status_code, 200)
        self.assertEqual(auth_resp.get('X-Robots-Tag'), 'noindex, nofollow')

    def test_invalid_integer_query_params_do_not_500(self):
        resp_web = self.client.get(reverse('goals:list') + '?arc_id=not-an-int')
        self.assertEqual(resp_web.status_code, 200)

        api = APIClient()
        api.force_authenticate(user=self.user)
        for path in ['/api/v1/goals/?arc=abc', '/api/v1/milestones/?goal=abc', '/api/v1/tasks/?goal=abc&arc=xyz']:
            with self.subTest(path=path):
                r = api.get(path)
                self.assertEqual(r.status_code, 200)
                self.assertEqual(r.data['results'], [])

    def test_blueprint_draft_clamps_days_offset(self):
        ok, cleaned, errors = validate_blueprint_draft({
            'name': 'Test',
            'objective': 'Obj',
            'start_date': '2026-01-01',
            'end_date': '2026-03-01',
            'goals': [{
                'title': 'G',
                'milestones': [{'title': 'M', 'days_offset': 999999999}],
                'tasks': [{'title': 'T', 'days_offset': -999999999}],
            }],
        })
        self.assertTrue(ok, errors)
        self.assertEqual(cleaned['goals'][0]['milestones'][0]['days_offset'], 3650)
        self.assertEqual(cleaned['goals'][0]['tasks'][0]['days_offset'], -365)

    def test_timezone_and_avatar_validation(self):
        form_tz = ProfileUpdateForm(data={'timezone': 'Invalid/Timezone'})
        self.assertFalse(form_tz.is_valid())
        self.assertIn('timezone', form_tz.errors)

        arc_form = ArcForm(data={
            'name': 'A',
            'objective': 'O',
            'start_date': date(2026, 1, 1),
            'end_date': date(2026, 2, 1),
            'status': 'ACTIVE',
            'timezone': 'Bad/Zone',
        })
        self.assertFalse(arc_form.is_valid())
        self.assertIn('timezone', arc_form.errors)

        oversized = SimpleUploadedFile('big.png', b'0' * (5 * 1024 * 1024 + 1), content_type='image/png')
        form_avatar = ProfileUpdateForm(data={'timezone': 'UTC'}, files={'avatar': oversized})
        self.assertFalse(form_avatar.is_valid())
        self.assertIn('avatar', form_avatar.errors)

    def test_api_uncomplete_and_undo_revoke_xp(self):
        api = APIClient()
        api.force_authenticate(user=self.user)

        api.post(f'/api/v1/tasks/{self.task.pk}/complete/')
        self.assertTrue(XPEvent.objects.filter(user=self.user, source_type='task', source_id=str(self.task.pk)).exists())
        api.post(f'/api/v1/tasks/{self.task.pk}/uncomplete/')
        self.assertFalse(XPEvent.objects.filter(user=self.user, source_type='task', source_id=str(self.task.pk)).exists())

        api.post(f'/api/v1/habits/{self.habit.pk}/complete/')
        self.assertTrue(XPEvent.objects.filter(user=self.user, source_type='habit').exists())
        api.post(f'/api/v1/habits/{self.habit.pk}/undo/')
        self.assertFalse(XPEvent.objects.filter(user=self.user, source_type='habit').exists())

    def test_idor_isolation(self):
        self.assertEqual(self.other_client.post(reverse('tasks:complete', args=[self.task.pk])).status_code, 404)
        api_other = APIClient()
        api_other.force_authenticate(user=self.other)
        self.assertEqual(api_other.get(f'/api/v1/tasks/{self.task.pk}/').status_code, 404)
        self.assertEqual(api_other.get(f'/api/v1/goals/{self.goal.pk}/').status_code, 404)

    def test_analytics_invalid_arc_id_does_not_500(self):
        resp_web = self.client.get('/analytics/?arc_id=not-an-int')
        self.assertEqual(resp_web.status_code, 200)

        api = APIClient()
        api.force_authenticate(user=self.user)
        resp_api = api.get('/api/v1/analytics/?arc_id=not-an-int')
        self.assertEqual(resp_api.status_code, 200)

    def test_api_profile_and_arc_serializer_hardening(self):
        from api.serializers import ProfileSerializer, ArcSerializer
        s_tz = ProfileSerializer(data={'timezone': 'Invalid/Zone'})
        self.assertFalse(s_tz.is_valid())
        self.assertIn('timezone', s_tz.errors)

        s_prefs_type = ProfileSerializer(data={'preferences': ['not', 'a', 'dict']})
        self.assertFalse(s_prefs_type.is_valid())
        self.assertIn('preferences', s_prefs_type.errors)

        s_prefs_big = ProfileSerializer(data={'preferences': {'blob': 'x' * 20000}})
        self.assertFalse(s_prefs_big.is_valid())
        self.assertIn('preferences', s_prefs_big.errors)

        s_arc = ArcSerializer(data={
            'name': 'Arc',
            'objective': 'Obj',
            'start_date': '2026-01-01',
            'end_date': '2026-02-01',
            'timezone': 'Bad/Zone',
        })
        self.assertFalse(s_arc.is_valid())
        self.assertIn('timezone', s_arc.errors)

    def test_csp_header_and_robots_focus_disallow(self):
        resp = self.client.get(reverse('focus:index'))
        csp = resp.get('Content-Security-Policy', '')
        self.assertIn("object-src 'none'", csp)
        self.assertIn("frame-ancestors 'none'", csp)
        self.assertIn("form-action 'self'", csp)

        robots = self.anon_client.get('/robots.txt')
        self.assertEqual(robots.status_code, 200)
        self.assertIn('Disallow: /focus/', robots.content.decode('utf-8'))
