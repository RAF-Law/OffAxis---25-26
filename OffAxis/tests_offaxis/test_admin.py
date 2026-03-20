from datetime import timedelta
from decimal import Decimal

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from OffAxis.models import Address, Artist, Gig, Venue


class AdminTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_superuser("admin", "a@example.com", "pass")
        self.staff = User.objects.create_user(
            "staff", "staff@example.com", "pass", is_staff=True
        )
        self.non_staff = User.objects.create_user("normal", "n@example.com", "pass")

        self.address = Address.objects.create(
            line_1="1 Test St",
            line_2="",
            city="Glasgow",
            state_or_province="Glasgow",
            post_code="G1 1AA",
            country="UK",
        )
        self.venue = Venue.objects.create(
            name="Test Venue",
            address=self.address,
            description="Venue description",
        )

        now = timezone.now()
        self.unapproved_artists = []
        for i in range(6):
            u = User.objects.create_user(f"user{i}", f"user{i}@example.com", "pass")
            u.date_joined = now + timedelta(minutes=i)
            u.save()
            self.unapproved_artists.append(Artist.objects.create(user=u, is_approved=False))

        self.approved_user = User.objects.create_user("approved_user", "ok@example.com", "pass")
        self.approved_artist = Artist.objects.create(user=self.approved_user, is_approved=True)

    def _make_artist(self, username, approved=False):
        u = User.objects.create_user(username, f"{username}@example.com", "pass")
        return Artist.objects.create(user=u, is_approved=approved)

    def _make_gig(self, artist, days_from_now=1, approved=False, stripe_product_id="prod_existing"):
        return Gig.objects.create(
            artist=artist,
            venue=self.venue,
            date=timezone.now() + timedelta(days=days_from_now),
            price=Decimal("10.00"),
            booking_fee=Decimal("1.25"),
            capacity=100,
            description=f"Gig for {artist.user.username}",
            is_approved=approved,
            stripe_product_id=stripe_product_id,
        )

    # Admin index dashboard tests
    def test_admin_index_requires_staff(self):
        self.client.force_login(self.non_staff)
        resp = self.client.get(reverse("admin:index"))
        self.assertEqual(resp.status_code, 302)
        self.assertIn("/admin/login/", resp["Location"])

    def test_admin_index_uses_custom_template(self):
        self.client.force_login(self.admin)
        resp = self.client.get(reverse("admin:index"))
        self.assertEqual(resp.status_code, 200)
        self.assertTemplateUsed(resp, "admin/index.html")

    def test_recent_unapproved_artists_count_is_five(self):
        self.client.force_login(self.admin)
        resp = self.client.get(reverse("admin:index"))
        recent = resp.context.get("recent_unapproved_artists")
        self.assertEqual(len(recent), 5)

    def test_admin_can_change_artist_permission(self):
        self.assertTrue(self.admin.has_perm("offaxis.change_artist"))

    def test_admin_context_contains_expected_dashboard_keys(self):
        self.client.force_login(self.admin)
        resp = self.client.get(reverse("admin:index"))

        expected = [
            "app_list",
            "unapproved_artists",
            "approved_artists",
            "cms",
            "recent_unapproved_artists",
            "approved_gigs",
            "unapproved_gigs",
            "upcoming_unapproved_gigs",
        ]
        for key in expected:
            self.assertIn(key, resp.context)

    # Awaiting artist approval page tests
    def test_awaiting_artist_page_requires_staff(self):
        self.client.force_login(self.non_staff)
        resp = self.client.get(reverse("admin:awaiting_artist_approval"))
        self.assertEqual(resp.status_code, 302)
        self.assertIn("/admin/login/", resp["Location"])

    def test_awaiting_artist_page_renders_and_splits_lists(self):
        self.client.force_login(self.admin)
        resp = self.client.get(reverse("admin:awaiting_artist_approval"))

        self.assertEqual(resp.status_code, 200)
        self.assertTemplateUsed(resp, "admin/awaiting_artist_approval.html")

        unapproved = resp.context["unapproved_artists"]
        approved = resp.context["approved_artists"]

        self.assertTrue(all(not a.is_approved for a in unapproved))
        self.assertTrue(all(a.is_approved for a in approved))
        self.assertIn(self.approved_artist, approved)

    # Awaiting gig approval page tests
    def test_awaiting_gig_page_requires_staff(self):
        self.client.force_login(self.non_staff)
        resp = self.client.get(reverse("admin:awaiting_gig_approval"))
        self.assertEqual(resp.status_code, 302)
        self.assertIn("/admin/login/", resp["Location"])

    def test_awaiting_gig_page_renders_context_and_change_urls(self):
        artist_a = self._make_artist("gig_artist_a", approved=True)
        artist_b = self._make_artist("gig_artist_b", approved=True)

        g1 = self._make_gig(artist_a, days_from_now=3, approved=False)
        g2 = self._make_gig(artist_b, days_from_now=1, approved=False)
        g3 = self._make_gig(artist_a, days_from_now=2, approved=True)

        self.client.force_login(self.admin)
        resp = self.client.get(reverse("admin:awaiting_gig_approval"))

        self.assertEqual(resp.status_code, 200)
        self.assertTemplateUsed(resp, "admin/awaiting_gig_approval.html")

        unapproved = resp.context["unapproved_gigs"]
        approved = resp.context["approved_gigs"]

        self.assertIn(g1, unapproved)
        self.assertIn(g2, unapproved)
        self.assertIn(g3, approved)
        self.assertTrue(all(hasattr(g, "admin_change_url") for g in unapproved + approved))

        unapproved_dates = [g.date for g in unapproved]
        self.assertEqual(unapproved_dates, sorted(unapproved_dates))

    # Single artist toggle API
    def test_toggle_artist_approval_requires_staff(self):
        artist = self.unapproved_artists[0]
        self.client.force_login(self.non_staff)

        resp = self.client.post(
            reverse("admin_toggle_artist_approval"),
            {"slug": artist.slug, "approve": "true"},
        )
        self.assertEqual(resp.status_code, 302)
        self.assertIn("/admin/login/", resp["Location"])

    def test_toggle_artist_approval_missing_slug_returns_400(self):
        self.client.force_login(self.admin)
        resp = self.client.post(reverse("admin_toggle_artist_approval"), {"approve": "true"})
        self.assertEqual(resp.status_code, 400)
        self.assertEqual(resp.json()["error"], "missing slug")

    def test_toggle_artist_approval_sets_true_and_false(self):
        artist = self.unapproved_artists[0]
        self.client.force_login(self.admin)

        resp_true = self.client.post(
            reverse("admin_toggle_artist_approval"),
            {"slug": artist.slug, "approve": "true"},
        )
        artist.refresh_from_db()
        self.assertEqual(resp_true.status_code, 200)
        self.assertTrue(artist.is_approved)
        self.assertTrue(resp_true.json()["is_approved"])

        resp_false = self.client.post(
            reverse("admin_toggle_artist_approval"),
            {"slug": artist.slug, "approve": "false"},
        )
        artist.refresh_from_db()
        self.assertEqual(resp_false.status_code, 200)
        self.assertFalse(artist.is_approved)
        self.assertFalse(resp_false.json()["is_approved"])

    # Batch artist toggle API
    def test_toggle_artist_approvals_batch_invalid_json(self):
        self.client.force_login(self.admin)
        resp = self.client.post(
            reverse("admin_toggle_artist_approvals_batch"),
            data="{not-valid-json",
            content_type="application/json",
        )
        self.assertEqual(resp.status_code, 400)
        self.assertEqual(resp.json()["error"], "Invalid JSON")

    def test_toggle_artist_approvals_batch_updates_multiple(self):
        a1 = self.unapproved_artists[0]
        a2 = self.unapproved_artists[1]

        self.client.force_login(self.admin)
        resp = self.client.post(
            reverse("admin_toggle_artist_approvals_batch"),
            data={
                "approvals": [
                    {"slug": a1.slug, "approve": True},
                    {"slug": a2.slug, "approve": True},
                ]
            },
            content_type="application/json",
        )

        self.assertEqual(resp.status_code, 200)
        payload = resp.json()
        self.assertTrue(payload["success"])
        self.assertIn(a1.slug, payload["updated"])
        self.assertIn(a2.slug, payload["updated"])

        a1.refresh_from_db()
        a2.refresh_from_db()
        self.assertTrue(a1.is_approved)
        self.assertTrue(a2.is_approved)

    # Batch gig toggle API
    def test_toggle_gig_approvals_batch_invalid_payload(self):
        self.client.force_login(self.admin)
        resp = self.client.post(
            reverse("admin_toggle_gig_approvals_batch"),
            data={"approvals": "not-a-list"},
            content_type="application/json",
        )
        self.assertEqual(resp.status_code, 400)
        self.assertEqual(resp.json()["error"], "Invalid payload")

    def test_toggle_gig_approvals_batch_updates_gigs(self):
        artist = self._make_artist("batch_gig_artist", approved=True)
        g1 = self._make_gig(artist, days_from_now=5, approved=False, stripe_product_id="prod_1")
        g2 = self._make_gig(artist, days_from_now=6, approved=True, stripe_product_id="prod_2")

        self.client.force_login(self.admin)
        resp = self.client.post(
            reverse("admin_toggle_gig_approvals_batch"),
            data={
                "approvals": [
                    {"slug": str(g1.id), "approve": True},
                    {"slug": str(g2.id), "approve": False},
                ]
            },
            content_type="application/json",
        )

        self.assertEqual(resp.status_code, 200)
        payload = resp.json()
        self.assertTrue(payload["success"])
        self.assertIn(g1.id, payload["updated"])
        self.assertIn(g2.id, payload["updated"])

        g1.refresh_from_db()
        g2.refresh_from_db()
        self.assertTrue(g1.is_approved)
        self.assertFalse(g2.is_approved)

    # approve endpoints used by awaiting pages
    def test_approve_artist_endpoint_updates_artist(self):
        artist = self.unapproved_artists[2]
        self.client.force_login(self.admin)

        resp = self.client.post(reverse("approve_artist", args=[artist.slug]), {"approve": "1"})
        self.assertEqual(resp.status_code, 302)

        artist.refresh_from_db()
        self.assertTrue(artist.is_approved)

    def test_approve_gig_endpoint_updates_gig(self):
        artist = self._make_artist("approve_gig_artist", approved=True)
        gig = self._make_gig(artist, approved=False, stripe_product_id="prod_preexisting")

        self.client.force_login(self.admin)
        resp = self.client.post(reverse("approve_gig", args=[gig.id]), {"approve": "1"})
        self.assertEqual(resp.status_code, 302)

        gig.refresh_from_db()
        self.assertTrue(gig.is_approved)
