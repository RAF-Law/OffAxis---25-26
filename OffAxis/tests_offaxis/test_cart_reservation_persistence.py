from django.test import TestCase
from django.utils import timezone
from datetime import timedelta
from OffAxis.models import Order, Cart


class OrderReservationPersistenceTests(TestCase):

    def test_set_reservation_persists_to_db(self):
        cart = Cart.objects.create()
        order = Order.objects.create(cart=cart)

        expiry = timezone.now() + timedelta(minutes=10)
        order.set_reservation("test-token", expiry)

        # Reload from DB
        order.refresh_from_db()

        self.assertEqual(order.pretix_reservation_token, "test-token")
        self.assertEqual(order.pretix_reservation_expires_at, expiry)

    def test_clear_reservation_persists_to_db(self):
        cart = Cart.objects.create()
        order = Order.objects.create(cart=cart)
        expiry = timezone.now() + timedelta(minutes=10)

        order.set_reservation("test-token", expiry)
        order.clear_reservation()

        order.refresh_from_db()

        self.assertIsNone(order.pretix_reservation_token)
        self.assertIsNone(order.pretix_reservation_expires_at)


class orderReservationExpiryTests(TestCase):

    def test_reservation_expired_when_no_expiry(self):
        cart = Cart.objects.create()
        order = Order.objects.create(cart=cart)

        self.assertTrue(order.reservation_expired())

    def test_reservation_expired_when_in_past(self):
        cart = Cart.objects.create()
        order = Order.objects.create(cart=cart)
        past_time = timezone.now() - timedelta(minutes=1)

        order.set_reservation("test-token", past_time)

        self.assertTrue(order.reservation_expired())

    def test_reservation_not_expired_when_in_future(self):
        cart = Cart.objects.create()
        order = Order.objects.create(cart=cart)
        future_time = timezone.now() + timedelta(minutes=10)

        order.set_reservation("test-token", future_time)

        self.assertFalse(order.reservation_expired())
