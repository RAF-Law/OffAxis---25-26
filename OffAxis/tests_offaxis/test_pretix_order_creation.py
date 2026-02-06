from decimal import Decimal
from unittest.mock import patch

from django.contrib.auth.models import User
from django.test import TestCase, override_settings
from django.utils import timezone

from OffAxis.helpers.pretix_client import PretixAPIError
from OffAxis.helpers.pretix_order import PretixOrderError, create_pretix_order_from_cart
from OffAxis.models import Address, Artist, Cart, CartItem, Client, Gig, Venue


class PretixOrderCreationTests(TestCase):
    def setUp(self):
        u = User.objects.create_user(username="a", email="a@test.com", password="pass")
        self.cart = Cart.objects.create()
        Client.objects.create(user=u, cart=self.cart)

        address = Address.objects.create(
            line_1="1 Test St",
            line_2="",
            country="GB",
            city="Glasgow",
            state_or_province="Scotland",
            post_code="G1 1AA",
        )
        self.venue = Venue.objects.create(
            name="Test Venue",
            address=address,
            description="desc"
        )

        artist_user = User.objects.create_user(
            username="artists",
            email="artist@tast.com",
            password="pass",
        )
        self.artist = Artist.objects.create(user=artist_user)
        self.gig = Gig.objects.create(
            artist=self.artist,
            venue=self.venue,
            date=timezone.now(),
            price=Decimal("10.00"),
            booking_fee=Decimal("1.25"),
            capacity=100,
            description="test gig",
            stripe_product_id="prod_test_123",
            pretix_item_id=123,
            pretix_variation_id=None,
            is_approved=True,
        )

    @override_settings(PRETIX_ORGANIZER="org", PRETIX_EVENT="event")
    @patch("OffAxis.helpers.pretix_order.reserve_cart_in_pretix")
    @patch("OffAxis.helpers.pretix_order.PretixClient.post")
    def test_create_order_from_cart_expands_quantity_to_positions(
        self,
        mock_post,
        mock_reserve,
    ):
        # pretending we already reserved in Pretix
        self.cart.pretix_reservation_token = "cart_abc123"
        self.cart.save()

        CartItem.objects.create(
            cart=self.cart,
            gig=self.gig,
            quantity=3,
            total_price=self.gig.full_price() * 3,
        )

        mock_post.return_value = {"code": "ABCD2", "status": "n"}

        result = create_pretix_order_from_cart(self.cart, email="a@test.com")

        self.assertEqual(result.code, "ABCD2")
        self.assertEqual(result.status, "n")

        args, kwargs = mock_post.call_args
        payload = kwargs["json"]
        self.assertEqual(payload["consume_carts"], ["cart_abc123"])
        self.assertEqual(len(payload["positions"]), 3)
        self.assertTrue(all(p["item"] == 123 for p in payload["positions"]))
        self.assertTrue(all(p.get("variation") is None for p in payload["positions"]))

    @override_settings(PRETIX_ORGANIZER="org", PRETIX_EVENT="event")
    def test_create_order_from_cart_requires_reservation_token(self):
        CartItem.objects.create(
            cart=self.cart,
            gig=self.gig,
            quantity=1,
            total_price=self.gig.full_price(),
        )

        with self.assertRaises(PretixOrderError):
            create_pretix_order_from_cart(self.cart, email="a@test.com")

    @override_settings(PRETIX_ORGANIZER="org", PRETIX_EVENT="event")
    @patch("OffAxis.helpers.pretix_order.reserve_cart_in_pretix")
    @patch("OffAxis.helpers.pretix_order.PretixClient.post")
    def test_create_order_handles_pretix_failure(
        self,
        mock_post,
        mock_reserve,
    ):
        self.cart.pretix_reservation_token = "cart_abc123"
        self.cart.save()

        CartItem.objects.create(
            cart=self.cart,
            gig=self.gig,
            quantity=1,
            total_price=self.gig.full_price(),
        )

        mock_post.side_effect = PretixAPIError("boom")

        with self.assertRaises(PretixOrderError):
            create_pretix_order_from_cart(self.cart, email="a@test.com")
