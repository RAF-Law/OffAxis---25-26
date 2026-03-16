from datetime import timedelta

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from OffAxis.models import Artist


class AdminTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_superuser("admin", "a@example.com", "pass")
        now = timezone.now()
        for i in range(6):
            u = User.objects.create_user(f"user{i}", f"user{i}@example.com", "pass")
            u.date_joined = now + timedelta(minutes=i)
            u.save()
            Artist.objects.create(user=u, is_approved=False)

    def test_recent_unapproved_artists_count_is_five(self):
        self.client.force_login(self.admin)
        resp = self.client.get(reverse("admin:index"))
        recent = resp.context.get("recent_unapproved_artists")
        self.assertEqual(len(recent), 5)

    def test_admin_can_change_artist_permission(self):
        self.assertTrue(self.admin.has_perm("offaxis.change_artist"))

    def test_admin_context_contains_app_list(self):
        self.client.force_login(self.admin)
        resp = self.client.get(reverse("admin:index"))
        self.assertIn("app_list", resp.context)
