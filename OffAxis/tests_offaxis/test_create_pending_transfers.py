from django.test import TestCase
from django.contrib.auth.models import User
from django.utils import timezone
from datetime import timedelta
from decimal import Decimal

from OffAxis.models import (
    Artist, Venue, Address, Gig,
    Cart, CartItem, Order, OrderItem,
    OrderArtistTotal, PendingTransfer
)

from OffAxis.helpers.checkout import distribute_funds_for_order


class PayoutTestCase(TestCase):

    def setUp(self):
        self.now = timezone.now()

        self.user1 = User.objects.create(username="artist1")
        self.user2 = User.objects.create(username="artist2")

        self.artist1 = Artist.objects.create(user=self.user1)
        self.artist2 = Artist.objects.create(user=self.user2)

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

        self.gig1 = Gig.objects.create(
            artist=self.artist1,
            venue=self.venue,
            date=self.now + timedelta(days=2),
            price=Decimal("10.00"),
            capacity=100,
            description="gig1"
        )

        self.gig2 = Gig.objects.create(
            artist=self.artist2,
            venue=self.venue,
            date=self.now + timedelta(days=20),
            price=Decimal("20.00"),
            capacity=100,
            description="gig2"
        )

        # cart
        self.cart = Cart.objects.create()

        CartItem.objects.create(
            cart=self.cart,
            gig=self.gig1,
            quantity=1,
            total_price=Decimal("10.00")
        )

        CartItem.objects.create(
            cart=self.cart,
            gig=self.gig2,
            quantity=1,
            total_price=Decimal("20.00")
        )

        # order
        self.order = Order.objects.create(
            user=self.user1,
            cart=self.cart,
            total_amount=Decimal("30.00"),
            stripe_payment_intent_id="pi_test"
        )

        # order items
        OrderItem.objects.create(
            order=self.order,
            gig=self.gig1,
            quantity=1,
            price_at_purchase=Decimal("10.00"),
            subtotal=Decimal("10.00")
        )

        OrderItem.objects.create(
            order=self.order,
            gig=self.gig2,
            quantity=1,
            price_at_purchase=Decimal("20.00"),
            subtotal=Decimal("20.00")
        )

        # artist totals
        OrderArtistTotal.objects.create(
            order=self.order,
            artist=self.artist1,
            amount=Decimal("10.00")
        )

        OrderArtistTotal.objects.create(
            order=self.order,
            artist=self.artist2,
            amount=Decimal("20.00")
        )

    def test_pending_transfers_created(self):
        distribute_funds_for_order(self.order, {"id": "pi_test"})

        pts = PendingTransfer.objects.all()

        self.assertEqual(pts.count(), 2)

        artists = {pt.artist for pt in pts}
        self.assertIn(self.artist1, artists)
        self.assertIn(self.artist2, artists)

    def test_amounts_correct(self):
        distribute_funds_for_order(self.order, {"id": "pi_test"})

        pt1 = PendingTransfer.objects.get(artist=self.artist1)
        pt2 = PendingTransfer.objects.get(artist=self.artist2)

        self.assertEqual(pt1.amount, 1000)  # £10 → 1000
        self.assertEqual(pt2.amount, 2000)

    def test_available_at_logic(self):
        distribute_funds_for_order(self.order, {"id": "pi_test"})

        pt1 = PendingTransfer.objects.get(artist=self.artist1)
        pt2 = PendingTransfer.objects.get(artist=self.artist2)

        # Stripe time
        stripe_time = self.now + timedelta(days=7)

        gig1_time = self.gig1.date + timedelta(days=1)
        gig2_time = self.gig2.date + timedelta(days=1)

        expected1 = max(stripe_time, gig1_time)
        expected2 = max(stripe_time, gig2_time)

        self.assertAlmostEqual(
            pt1.available_at,
            expected1,
            delta=timedelta(seconds=1)
        )
        self.assertAlmostEqual(
            pt2.available_at,
            expected2,
            delta=timedelta(seconds=1)
        )

    def test_idempotency(self):
        distribute_funds_for_order(self.order, {"id": "pi_test"})
        distribute_funds_for_order(self.order, {"id": "pi_test"})

        self.assertEqual(PendingTransfer.objects.count(), 2)
