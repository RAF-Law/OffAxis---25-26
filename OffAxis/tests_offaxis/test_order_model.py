from django.test import TestCase
from django.contrib.auth.models import User
from django.utils import timezone
from decimal import Decimal

from OffAxis.models import (
    Artist, Venue, Address, Gig,
    Cart, CartItem, Order, OrderItem
)

from OffAxis.helpers.checkout import (
    create_order_from_cart,
    mark_order_as_paid,
    mark_order_as_failed,
    order_already_processed,
    order_is_paid,
    order_is_failed
)


class OrderTestCase(TestCase):

    def setUp(self):
        # user + artist
        self.user = User.objects.create(username="testuser")
        self.artist = Artist.objects.create(user=self.user)

        # venue
        self.address = Address.objects.create(
            line_1="line1",
            line_2="line2",
            country="UK",
            city="London",
            state_or_province="",
            post_code="E1"
        )

        self.venue = Venue.objects.create(
            name="Venue",
            address=self.address,
            description="test"
        )

        # gig
        self.gig = Gig.objects.create(
            artist=self.artist,
            venue=self.venue,
            date=timezone.now(),
            price=Decimal("10.00"),
            booking_fee=Decimal("1.25"),
            capacity=100,
            description="gig"
        )

        # cart
        self.cart = Cart.objects.create()

        self.cart_item = CartItem.objects.create(
            cart=self.cart,
            gig=self.gig,
            quantity=2,
            total_price=Decimal("22.50")
        )

    # ==============================
    # create_order_from_cart
    # ==============================
    def test_create_order_from_cart(self):
        order = create_order_from_cart(
            None,
            self.cart,
            [self.cart_item],
            total_amount=Decimal("22.50"),
            customer_email="placeholder@test.com"
        )

        self.assertEqual(order.status, "pending")
        self.assertEqual(order.total_amount, Decimal("22.50"))

        items = OrderItem.objects.filter(order=order)
        self.assertEqual(items.count(), 1)

        item = items.first()
        self.assertEqual(item.quantity, 2)
        self.assertEqual(item.subtotal, Decimal("22.50"))

        # price_at_purchase = gig.full_price()
        self.assertEqual(item.price_at_purchase, self.gig.full_price())

    def test_mark_order_as_paid(self):
        order = create_order_from_cart(
            None,
            self.cart,
            [self.cart_item],
            total_amount=Decimal("22.50"),
            customer_email="placeholder@test.com"
        )

        mark_order_as_paid(order)

        order.refresh_from_db()

        self.assertEqual(order.status, "paid")
        self.assertIsNotNone(order.paid_at)
        self.assertIsNone(order.failed_at)

    def test_mark_order_as_paid_idempotent(self):
        order = create_order_from_cart(
            None,
            self.cart,
            [self.cart_item],
            total_amount=Decimal("22.50"),
            customer_email="placeholder@test.com"
        )

        mark_order_as_paid(order)
        first_paid_at = order.paid_at

        mark_order_as_paid(order)

        order.refresh_from_db()

        self.assertEqual(order.paid_at, first_paid_at)

    def test_mark_order_as_failed(self):
        order = create_order_from_cart(
            None,
            self.cart,
            [self.cart_item],
            total_amount=Decimal("22.50"),
            customer_email="placeholder@test.com"
        )

        mark_order_as_failed(order, reason="payment error")

        order.refresh_from_db()

        self.assertEqual(order.status, "failed")
        self.assertIsNotNone(order.failed_at)
        self.assertEqual(order.failure_reason, "payment error")

    def test_mark_order_as_failed_idempotent(self):
        order = create_order_from_cart(
            None,
            self.cart,
            [self.cart_item],
            total_amount=Decimal("22.50"),
            customer_email="placeholder@test.com"
        )

        mark_order_as_failed(order, reason="error1")
        first_failed_at = order.failed_at

        mark_order_as_failed(order, reason="error2")

        order.refresh_from_db()

        self.assertEqual(order.failed_at, first_failed_at)
        self.assertEqual(order.failure_reason, "error1")

    def test_order_status_helpers(self):
        order = create_order_from_cart(
            None,
            self.cart,
            [self.cart_item],
            total_amount=Decimal("22.50"),
            customer_email="placeholder@test.com"
        )

        self.assertFalse(order_already_processed(order))
        self.assertFalse(order_is_paid(order))
        self.assertFalse(order_is_failed(order))

        mark_order_as_paid(order)

        order.refresh_from_db()

        self.assertTrue(order_already_processed(order))
        self.assertTrue(order_is_paid(order))
        self.assertFalse(order_is_failed(order))

    def test_order_status_failed_path(self):
        order = create_order_from_cart(
            None,
            self.cart,
            [self.cart_item],
            total_amount=Decimal("22.50"),
            customer_email="placeholder@test.com"
        )

        mark_order_as_failed(order, reason="fail")

        order.refresh_from_db()

        self.assertTrue(order_already_processed(order))
        self.assertFalse(order_is_paid(order))
        self.assertTrue(order_is_failed(order))
