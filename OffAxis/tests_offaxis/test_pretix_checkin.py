from datetime import timedelta
from decimal import Decimal
from uuid import uuid4

from django.contrib.auth.models import User
from django.test import TestCase
from django.utils import timezone

from OffAxis.helpers.pretix_checkin import PretixCheckinError, check_in_ticket
from OffAxis.models import Address, Artist, Gig, Ticket, Venue


class PretixCheckinTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="artistuser", password="testpass")
        self.artist = Artist.objects.create(user=self.user)
        
        self.other_user = User.objects.create_user(username="otherartist", password="testpass")
        self.other_artist = Artist.objects.create(user=self.other_user)
        
        self.address = Address.objects.create(
            line_1="1 Test Street",
            line_2="",
            country="UK",
            city="Glasgow",
            state_or_province="Scotland",
            post_code="G1 1AA"
        )
        
        self.venue = Venue.objects.create(
            name="Test Venue",
            address=self.address,
            description="Venue desc",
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
        
        self.other_gig = Gig.objects.create(
            artist=self.other_artist,
            venue=self.venue,
            date=timezone.now() + timedelta(days=2),
            price=Decimal("12.00"),
            booking_fee=Decimal("1.25"),
            capacity=50,
            description="Other Test Gig",
            is_approved=True,
            pretix_item_id=456,
            pretix_variation_id=None,
        )
        
    def test_check_in_valid_ticket(self):
        ticket =  Ticket.objects.create(
            gig=self.gig,
            user=None,
            checkout_email="test@example.com",
            checkout_name="Test User",
            checkout_postcode="G1 1AA",
            checkout_country="UK",
            purchase_price=Decimal("11.25"),
            discount_used="",
            qr_code_data=uuid4(),
        )
        
        checked_in_ticket = check_in_ticket(str(ticket.qr_code_data), self.artist)
        
        ticket.refresh_from_db()
        
        self.assertEqual(checked_in_ticket.id, ticket.id)
        self.assertTrue(ticket.is_used)
    
    def test_check_in_invalid_ticket_code(self):
        with self.assertRaises(PretixCheckinError) as context:
            check_in_ticket(str(uuid4()), self.artist)
        
        self.assertEqual(str(context.exception), "Ticket Not Found.")
    
    def test_check_in_for_wrong_artist(self):
        ticket =  Ticket.objects.create(
            gig=self.other_gig,
            user=None,
            checkout_email="wrong@example.com",
            checkout_name="Wrong Artist User",
            checkout_postcode="G2 2BB",
            checkout_country="UK",
            purchase_price=Decimal("13.25"),
            discount_used="",
            qr_code_data=uuid4(),
        )
        
        with self.assertRaises(PretixCheckinError) as context:
            check_in_ticket(str(ticket.qr_code_data), self.artist)
        
        self.assertEqual(str(context.exception), "This ticket does not belong to this artist.")
    
    def test_check_in_already_used_ticket(self):
        ticket =  Ticket.objects.create(
            gig=self.gig,
            user=None,
            checkout_email="user@example.com",
            checkout_name="Used User",
            checkout_postcode="G1 1AA",
            checkout_country="UK",
            purchase_price=Decimal("11.25"),
            discount_used="",
            qr_code_data=uuid4(),
            is_used=True,
        )
        
        with self.assertRaises(PretixCheckinError) as context:
            check_in_ticket(str(ticket.qr_code_data), self.artist)
        
        self.assertEqual(str(context.exception), "Ticket has already been checked in.")
