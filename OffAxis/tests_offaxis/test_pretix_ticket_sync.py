from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import patch

from django.contrib.auth.models import User
from django.test import TestCase
from django.utils import timezone

from OffAxis.helpers.pretix_client import PretixAPIError
from OffAxis.helpers.pretix_ticket_sync import sync_pretix_tickets_for_order


class PretixTicketSyncTests(TestCase):
    def setUp(self):
        from OffAxis.models import Address, Artist, Gig, Venue

        # create a user + artist
        artist_user = User.objects.create_user(
            username="artistuser",
            email="artist@example.com",
            password="password",
        )
        artist = Artist.objects.create(user=artist_user)

        # create address
        address = Address.objects.create(
            line_1="123 Test St",
            line_2="",
            country="UK",
            city="Glasgow",
            state_or_province="Scotland",
            post_code="G1 1AA",
        )

        # create venue
        venue = Venue.objects.create(
            name="Test Venue",
            address=address,
            description="Test venue",
        )

        # create a gig mapped to a pretix item
        self.gig = Gig.objects.create(
            artist=artist,
            venue=venue,
            date=timezone.now(),
            price=Decimal("10.00"),
            booking_fee=Decimal("1.25"),
            capacity=100,
            description="Test gig",
            is_approved=True,
            pretix_item_id=123,
            pretix_variation_id=None,
        )

        # create a local PretixOrder
        self.order = SimpleNamespace(
            organizer="testorg",
            event="testevent",
            code="ABCD1",
        )

    @patch("OffAxis.helpers.pretix_ticket_sync.PretixClient.get")
    def test_paid_order_creates_ticket(self, mock_get):
        from OffAxis.models import Ticket

        mock_get.return_value = {
            "code": "ABCD1",
            "status": "p",
            "email": "buyer@example.com",
            "positions": [
                {
                    "id": 999,
                    "item": 123,
                    "attendee_email": "buyer@example.com",
                    "attendee_name": "Buyer Name",
                    "secret": "11111111-1111-1111-1111-111111111111",
                }
            ],
        }

        sync_pretix_tickets_for_order(self.order)
        self.assertEqual(Ticket.objects.count(), 1)

        t = Ticket.objects.first()
        self.assertEqual(t.gig_id, self.gig.id)
        self.assertEqual(t.checkout_email, "buyer@example.com")
        self.assertEqual(t.checkout_name, "Buyer Name")
        self.assertEqual(str(t.qr_code_data), "11111111-1111-1111-1111-111111111111")

    @patch("OffAxis.helpers.pretix_ticket_sync.PretixClient.get")
    def test_not_paid_order_creates_nothing(self, mock_get):
        from OffAxis.models import Ticket

        mock_get.return_value = {
            "code": "ABCD1",
            "status": "n",
            "email": "buyer@example.com",
            "positions": [
                {
                    "id": 999,
                    "item": 123,
                    "attendee_email": "buyer@example.com",
                    "attendee_name": "Buyer Name",
                    "secret": "11111111-1111-1111-1111-111111111111",
                }
            ],
        }

        sync_pretix_tickets_for_order(self.order)
        self.assertEqual(Ticket.objects.count(), 0)

    @patch("OffAxis.helpers.pretix_ticket_sync.PretixClient.get")
    def test_idempotent_sync_no_duplicates(self, mock_get):
        from OffAxis.models import Ticket

        mock_get.return_value = {
            "code": "ABCD1",
            "status": "p",
            "email": "buyer@example.com",
            "positions": [
                {
                    "id": 999,
                    "item": 123,
                    "attendee_email": "buyer@example.com",
                    "attendee_name": "Buyer Name",
                    "secret": "11111111-1111-1111-1111-111111111111",
                }
            ],
        }

        sync_pretix_tickets_for_order(self.order)
        sync_pretix_tickets_for_order(self.order)

        self.assertEqual(Ticket.objects.count(), 1)

    @patch("OffAxis.helpers.pretix_ticket_sync.PretixClient.get")
    def test_links_ticket_to_client_if_user_exists(self, mock_get):
        from OffAxis.models import Client, Ticket

        u = User.objects.create_user(
            username="buyer", email="buyer@example.com", password="x"
        )
        client = Client.objects.create(user=u)

        mock_get.return_value = {
            "code": "ABCD1",
            "status": "p",
            "email": "buyer@example.com",
            "positions": [
                {
                    "id": 999,
                    "item": 123,
                    "attendee_email": "buyer@example.com",
                    "attendee_name": "Buyer Name",
                    "secret": "11111111-1111-1111-1111-111111111111",
                }
            ],
        }

        sync_pretix_tickets_for_order(self.order)

        t = Ticket.objects.first()
        self.assertIsNotNone(t.user)
        self.assertEqual(t.user_id, client.id)

    @patch("OffAxis.helpers.pretix_ticket_sync.PretixClient.get")
    def test_failure_does_not_raise(self, mock_get):
        from OffAxis.models import Ticket

        mock_get.side_effect = PretixAPIError("Pretix down")
        sync_pretix_tickets_for_order(self.order)
        self.assertEqual(Ticket.objects.count(), 0)
