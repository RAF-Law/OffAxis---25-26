from __future__ import annotations

import uuid
from datetime import timedelta
from decimal import Decimal
from unittest.mock import patch

from django.contrib.auth.models import User
from django.test import TestCase, override_settings
from django.utils import timezone

from OffAxis.helpers.pretix_client import PretixAPIError
from OffAxis.helpers.pretix_order import (PretixOrderError,
                                          create_pretix_order_from_cart)
from OffAxis.helpers.pretix_reservation import (PretixReservationError,
                                                reserve_cart_in_pretix)
from OffAxis.helpers.pretix_webhook import handle_pretix_webhook
from OffAxis.models import (Address, Artist, Cart, CartItem, Client, Gig,
                            Ticket, Venue)


class NetworkCallAttempted(Exception):
    pass


def _blocked_request(*_args, **kwargs):
    raise NetworkCallAttempted("A real network call was attempted.")


@override_settings(
    PRETIX_BASE_URL="https://pretix.example.invalid",
    PRETIX_API_TOKEN="DUMMY_TOKEN",
    PRETIX_ORGANIZER="offaxisgigs",
    PRETIX_EVENT="offaxis-test",
)
class PretixCheckoutIntegrationTests(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            username="artist_user",
            email="artist@example.com",
            password="pass",
        )
        self.artist = Artist.objects.create(user=self.user)

        self.address = Address.objects.create(
            line_1="1 Test St",
            line_2="",
            country="UK",
            city="Glasgow",
            state_or_province="Scotland",
            post_code="G1 1AA",
        )

        self.venue = Venue.objects.create(
            name="Test Venue",
            address=self.address,
            description="Test",
        )

        self.gig = Gig.objects.create(
            artist=self.artist,
            venue=self.venue,
            date=timezone.now() + timedelta(days=1),
            price=Decimal("10.00"),
            booking_fee=Decimal("1.25"),
            capacity=100,
            description="Test Gig",
            is_approved=True,
            pretix_item_id=123,
            pretix_variation_id=None,
        )

        self.cart = Cart.objects.create()

        CartItem.objects.create(
            cart=self.cart,
            gig=self.gig,
            quantity=2,
            total_price=Decimal("22.50"),
        )

    def test_reservation_then_order_creation(self):

        expires_iso = (timezone.now() + timedelta(minutes=15)).isoformat()
        reservation_response = {"token": "RESV_TOKEN", "expires": expires_iso}
        order_response = {"code": "ABC12", "status": "n", "url": None}

        with patch(
            "OffAxis.helpers.pretix_client.requests.get",
            side_effect=_blocked_request,
        ), patch(
            "OffAxis.helpers.pretix_client.requests.post",
            side_effect=_blocked_request,
        ), patch(
            "OffAxis.helpers.pretix_client.PretixClient.post",
            side_effect=[reservation_response, reservation_response, order_response],
        ) as mock_post:
            # call reserve directly
            reserve_cart_in_pretix(self.cart)

            self.cart.refresh_from_db()
            self.assertEqual(self.cart.pretix_reservation_token, "RESV_TOKEN")
            self.assertIsNotNone(self.cart.pretix_reservation_expires_at)

            # then create order ( no re-reservation; token is valid
            result = create_pretix_order_from_cart(
                self.cart,
                email="buyer@example.com",
            )

            self.assertEqual(result.code, "ABC12")
            self.assertEqual(result.status, "n")

            # validate our second POST payload includes 'consume_carts=[token]'
            # call 0 for the reservation endpoint, 1 for the order endpoint
            _, kwargs_order = mock_post.call_args_list[2]
            payload = kwargs_order.get("json") or {}

            self.assertEqual(payload.get("consume_carts"), ["RESV_TOKEN"])
            self.assertEqual(payload.get("email"), "buyer@example.com")

    def test_reservation_failure_does_not_corrupt_cart_state(self):
        # reservation fails -> cart should not gain token
        with patch(
            "OffAxis.helpers.pretix_client.requests.get", side_effect=_blocked_request
        ), patch(
            "OffAxis.helpers.pretix_client.requests.post",
            side_effect=_blocked_request,
        ), patch(
            "OffAxis.helpers.pretix_client.PretixClient.post",
            side_effect=PretixAPIError("Pretix Services Down"),
        ):
            with self.assertRaises(PretixReservationError):
                reserve_cart_in_pretix(self.cart)

            self.cart.refresh_from_db()
            self.assertIsNone(self.cart.pretix_reservation_token)
            self.assertIsNone(self.cart.pretix_reservation_expires_at)

    def test_webhook_paid_creates_ticket_and_is_idempotent(self):
        attendee_email = "attendee@example.com"

        # create a user with a matching email to confirm linking behavior
        buyer_user = User.objects.create_user(
            username="buyer_user",
            email=attendee_email,
            password="pass",
        )

        buyer_client = Client.objects.create(user=buyer_user)
        secret_uuid = str(uuid.uuid4())

        pretix_order_payload = {
            "status": "p",
            "buyer_email": "buyer@example.com",
            "positions": [
                {
                    "secret": secret_uuid,
                    "item": 123,
                    "attendee_email": attendee_email,
                    "attendee_name": "Attendee Name",
                }
            ],
        }

        payload = {
            "action": "pretix.event.order.paid",
            "notification_id": "notif-1",
            "organizer": "offaxisgigs",
            "event": "offaxis-test",
            "code": "ORDER1",
        }

        with patch(
            "OffAxis.helpers.pretix_client.requests.get",
            side_effect=_blocked_request,
        ), patch(
            "OffAxis.helpers.pretix_client.requests.get",
            side_effect=_blocked_request,
        ), patch(
            "OffAxis.helpers.pretix_ticket_sync.PretixClient.get",
            return_value=pretix_order_payload,
        ):
            handle_pretix_webhook(payload)
            handle_pretix_webhook(payload)  # should be ignored

            self.assertEqual(Ticket.objects.count(), 1)
            ticket = Ticket.objects.first()
            self.assertEqual(ticket.gig_id, self.gig.id)
            self.assertEqual(ticket.checkout_email, attendee_email)
            self.assertEqual(ticket.user_id, buyer_client.id)

        def test_webhook_paid_but_ticket_fetch_fails(self):

            payload = {
                "action": "pretix.event.order.paid",
                "notification_id": "notif-2",
                "organizer": "offaxisgigs",
                "event": "offaxis-test",
                "code": "ORDER2",
            }
            # fetch_pretix_order returns None if PretixClient.get raises PretixAPIError
            with patch(
                "OffAxis.helpers.pretix_client.requests.get",
                side_effect=_blocked_request,
            ), patch(
                "OffAxis.helpers.pretix_client.requests.post",
                side_effect=_blocked_request,
            ), patch(
                "OffAxis.helpers.pretix_ticket_sync.PretixClient.get",
                side_effect=PretixAPIError("Pretix GET Failed"),
            ):
                handle_pretix_webhook(payload)

            self.assertEqual(Ticket.objects.count(), 0)

        def test_order_creation_failures_are_explicit(self):
            expires_iso = (timezone.now() + timedelta(minutes=15)).isoformat()
            reservation_response = {
                "token": "RESV_TOKEN",
                "expires": expires_iso,
            }

            with patch(
                "OffAxis.helpers.pretix_client.requests.get",
                side_effect=_blocked_request,
            ), patch(
                "OffAxis.helpers.pretix_client.requests.post",
                side_effect=_blocked_request,
            ), patch(
                "OffAxis.helpers.pretix_client.PretixClient.post",
                side_effect=[reservation_response, PretixAPIError("Order failed")],
            ):
                with self.assertRaises(PretixOrderError):
                    create_pretix_order_from_cart(self.cart, email="buyer@example.com")

            # reservations should continue to be stored; order failures should not clear them.
            self.cart.refresh_from_db()
            self.assertEqual(self.cart.pretix_reservation_token, "RESV_TOKEN")
            self.assertIsNotNone(self.cart.pretix_reservation_expires_at)
