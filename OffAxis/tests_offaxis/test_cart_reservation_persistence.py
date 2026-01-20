

from django.test import TestCase
from django.utils import timezone
from datetime import timedelta
from offaxis.models import Cart


class CartReservationPersistenceTests(TestCase):

    def test_set_reservation_persists_to_db(self):
        cart = Cart.objects.create()

        expiry = timezone.now() + timedelta(minutes=10)
        cart.set_reservation("test-token", expiry)

        # Reload from DB
        cart.refresh_from_db()

        self.assertEqual(cart.pretix_reservation_token, "test-token")
        self.assertEqual(cart.pretix_reservation_expires_at, expiry)

    def test_clear_reservation_persists_to_db(self):
        cart = Cart.objects.create()
        expiry = timezone.now() + timedelta(minutes=10)

        cart.set_reservation("test-token", expiry)
        cart.clear_reservation()

        cart.refresh_from_db()

        self.assertIsNone(cart.pretix_reservation_token)
        self.assertIsNone(cart.pretix_reservation_expires_at)


class CartReservationExpiryTests(TestCase):

    def test_reservation_expired_when_no_expiry(self):
        cart = Cart.objects.create()

        self.assertTrue(cart.reservation_expired())

    def test_reservation_expired_when_in_past(self):
        cart = Cart.objects.create()
        past_time = timezone.now() - timedelta(minutes=1)

        cart.set_reservation("test-token", past_time)

        self.assertTrue(cart.reservation_expired())

    def test_reservation_not_expired_when_in_future(self):
        cart = Cart.objects.create()
        future_time = timezone.now() + timedelta(minutes=10)

        cart.set_reservation("test-token", future_time)

        self.assertFalse(cart.reservation_expired())
