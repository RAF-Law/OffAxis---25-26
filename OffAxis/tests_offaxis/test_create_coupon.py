from django.test import TestCase
from django.contrib.auth.models import User
from django.urls import reverse
from django.utils import timezone
from decimal import Decimal
from datetime import timedelta

from OffAxis.models import Artist, ArtistCoupon


class CouponTestCase(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            username="testuser",
            password="password123"
        )

        self.artist = Artist.objects.create(
            user=self.user,
            slug="testuser"
        )

        self.client.login(username="testuser", password="password123")

    def test_create_coupon_success(self):
        url = reverse("create_coupon", args=[self.artist.slug])

        data = {
            "code": "ABC12345",
            "type": "percentage",
            "num": "10.00",
            "expires_at": (timezone.now() + timedelta(days=1)).strftime("%Y-%m-%d %H:%M"),
        }

        response = self.client.post(url, data)

        self.assertEqual(response.status_code, 302)

        self.assertEqual(ArtistCoupon.objects.count(), 1)

        coupon = ArtistCoupon.objects.first()
        self.assertEqual(coupon.code, "ABC12345")
        self.assertEqual(coupon.artist, self.artist)

    def test_create_coupon_invalid_code(self):
        url = reverse("create_coupon", args=[self.artist.slug])

        data = {
            "code": "abc",
            "type": "percentage",
            "num": "10.00",
            "expires_at": (timezone.now() + timedelta(days=1)).strftime("%Y-%m-%d %H:%M"),
        }

        response = self.client.post(url, data)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(ArtistCoupon.objects.count(), 0)

    def test_create_coupon_past_expiry(self):
        url = reverse("create_coupon", args=[self.artist.slug])

        data = {
            "code": "ABC12345",
            "type": "percentage",
            "num": "10.00",
            "expires_at": (timezone.now() - timedelta(days=1)).strftime("%Y-%m-%d %H:%M"),
        }

        response = self.client.post(url, data)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(ArtistCoupon.objects.count(), 0)

    def test_delete_coupon_success(self):
        coupon = ArtistCoupon.objects.create(
            artist=self.artist,
            code="ABC12345",
            type="percentage",
            num=Decimal("10.00"),
            expires_at=timezone.now() + timedelta(days=1),
        )

        url = reverse("delete_coupon", args=[coupon.id])

        response = self.client.post(url)

        self.assertEqual(response.status_code, 302)
        self.assertEqual(ArtistCoupon.objects.count(), 0)

    def test_delete_coupon_permission_denied(self):
        other_user = User.objects.create_user(
            username="other",
            password="password123"
        )

        coupon = ArtistCoupon.objects.create(
            artist=self.artist,
            code="ABC12345",
            type="percentage",
            num=Decimal("10.00"),
            expires_at=timezone.now() + timedelta(days=1),
        )

        self.client.login(username="other", password="password123")

        url = reverse("delete_coupon", args=[coupon.id])

        response = self.client.post(url)

        self.assertEqual(response.status_code, 302)
        self.assertEqual(ArtistCoupon.objects.count(), 1)
