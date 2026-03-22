from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from decimal import Decimal
from datetime import timedelta
import json

from OffAxis.models import Cart, Gig, User, Artist, CartItem, ArtistCoupon, CartCoupon, Address, Venue


class CouponApplyTests(TestCase):
    def setUp(self):
        self.user1 = User.objects.create_user(username="artist1")
        self.user2 = User.objects.create_user(username="artist2")

        self.artist1 = Artist.objects.create(user=self.user1)
        self.artist2 = Artist.objects.create(user=self.user2)

        self.address = Address.objects.create(
            line_1="line1",
            line_2="line2",
            country="UK",
            city="Glasgow",
            state_or_province="Scotland",
            post_code="G1"
        )

        self.venue = Venue.objects.create(
            name="Test Venue",
            address=self.address,
            description="desc"
        )

        self.gig1 = Gig.objects.create(
            artist=self.artist1,
            venue=self.venue,
            date=timezone.now() + timedelta(days=1),
            price=Decimal("10.00"),
            capacity=100,
            description="gig1"
        )

        self.gig2 = Gig.objects.create(
            artist=self.artist2,
            venue=self.venue,
            date=timezone.now() + timedelta(days=1),
            price=Decimal("20.00"),
            capacity=100,
            description="gig2"
        )

        self.cart = Cart.objects.create()

        self.item1 = CartItem.objects.create(
            cart=self.cart,
            gig=self.gig1,
            quantity=2,
            total_price=Decimal("20.00")
        )

        self.item2 = CartItem.objects.create(
            cart=self.cart,
            gig=self.gig2,
            quantity=1,
            total_price=Decimal("20.00")
        )

        self.url = reverse("apply_coupon")
        self.client.cookies["cart_id"] = str(self.cart.id)

    def test_invalid_coupon(self):
        response = self.client.post(
            self.url,
            data=json.dumps({"code": "INVALID1"}),
            content_type="application/json"
        )
        self.assertFalse(response.json()["success"])

    def test_expired_coupon(self):
        coupon = ArtistCoupon.objects.create(
            artist=self.artist1,
            code="EXPIRED1",
            type="percentage",
            num=Decimal("10"),
            expires_at=timezone.now() - timedelta(days=1),
            is_active=True,
        )

        response = self.client.post(
            self.url,
            data=json.dumps({"code": "EXPIRED1"}),
            content_type="application/json"
        )

        coupon.refresh_from_db()
        self.assertFalse(response.json()["success"])
        self.assertFalse(coupon.is_active)

    def test_coupon_not_applicable(self):
        coupon = ArtistCoupon.objects.create(
            artist=self.artist1,
            code="ONLYA001",
            type="percentage",
            num=Decimal("10"),
            expires_at=timezone.now() + timedelta(days=1),
            is_active=True,
        )

        self.item1.delete()

        response = self.client.post(
            self.url,
            data=json.dumps({"code": "ONLYA001"}),
            content_type="application/json"
        )

        self.assertFalse(response.json()["success"])

    def test_percentage_discount(self):
        coupon = ArtistCoupon.objects.create(
            artist=self.artist1,
            code="PERC0010",
            type="percentage",
            num=Decimal("10"),
            expires_at=timezone.now() + timedelta(days=1),
            is_active=True,
        )

        response = self.client.post(
            self.url,
            data=json.dumps({"code": "PERC0010"}),
            content_type="application/json"
        )

        data = response.json()
        self.assertEqual(Decimal(data["discount"]), Decimal("2.00"))

    def test_fixed_discount_only_once(self):
        coupon = ArtistCoupon.objects.create(
            artist=self.artist1,
            code="FIXD0010",
            type="value",
            num=Decimal("10"),
            expires_at=timezone.now() + timedelta(days=1),
            is_active=True,
        )

        response = self.client.post(
            self.url,
            data=json.dumps({"code": "FIXD0010"}),
            content_type="application/json"
        )

        data = response.json()
        self.assertEqual(Decimal(data["discount"]), Decimal("10.00"))

    def test_discount_not_exceed_price(self):
        coupon = ArtistCoupon.objects.create(
            artist=self.artist1,
            code="BIGG0100",
            type="value",
            num=Decimal("100"),
            expires_at=timezone.now() + timedelta(days=1),
            is_active=True,
        )

        response = self.client.post(
            self.url,
            data=json.dumps({"code": "BIGG0100"}),
            content_type="application/json"
        )

        data = response.json()
        self.assertEqual(Decimal(data["discount"]), Decimal("20.00"))

    def test_coupon_only_affects_one_artist(self):
        coupon = ArtistCoupon.objects.create(
            artist=self.artist1,
            code="HALF0050",
            type="percentage",
            num=Decimal("50"),
            expires_at=timezone.now() + timedelta(days=1),
            is_active=True,
        )

        response = self.client.post(
            self.url,
            data=json.dumps({"code": "HALF0050"}),
            content_type="application/json"
        )

        data = response.json()
        self.assertEqual(Decimal(data["discount"]), Decimal("10.00"))

    def test_cartcoupon_created(self):
        coupon = ArtistCoupon.objects.create(
            artist=self.artist1,
            code="SAVE0010",
            type="percentage",
            num=Decimal("10"),
            expires_at=timezone.now() + timedelta(days=1),
            is_active=True,
        )

        self.client.post(
            self.url,
            data=json.dumps({"code": "SAVE0010"}),
            content_type="application/json"
        )

        self.assertTrue(
            CartCoupon.objects.filter(cart=self.cart, coupon=coupon).exists()
        )
