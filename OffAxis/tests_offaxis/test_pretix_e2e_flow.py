from decimal import Decimal
from uuid import uuid4

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from OffAxis.helpers.pretix_checkin import PretixCheckinError, check_in_ticket
from OffAxis.models import Address, Artist, Gig, Ticket, Venue


class PretixEndToEndFlowTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="artist_user",
            password="password123",
        )
        
        self.artist = Artist.objects.create(
            user=self.user,
            cart=None,
            bio="Test artist",
            is_approved=True
        )
        
        self.address = Address.objects.create(
            line_1="123 Test Street",
            line_2="",
            country="UK",
            city="Glasgow",
            state_or_province="Scotland",
            post_code="G1 1AA",
        )
        
        self.venue = Venue.objects.create(
            name="Test Venue",
            address=self.address,
            description="A venue for testing",
        )
        
        self.gig = Gig.objects.create(
            artist=self.artist,
            venue=self.venue,
            date=timezone.now() + timezone.timedelta(days=7),
            price=Decimal("10.00"),
            booking_fee=Decimal("1.25"),
            capacity=100,
            description="Pretix integration test gig",
           is_approved=True,
        )
        
        
        self.ticket_code = uuid4()
        
        self.ticket = Ticket.objects.create(
            gig=self.gig,
            user=None,
            checkout_email="buyer@test.com",
            checkout_name="Test Buyer",
            checkout_postcode="G1 1AA",
            checkout_country="UK",
            purchase_price=Decimal("11.25"),
            discount_used="",
            qr_code_data=self.ticket_code,
        )
        self.user = User.objects.get(pk=self.user.pk)
        self.client.force_login(self.user)
      
    #--------------------------------------
    # 1. Successful Flow
    #--------------------------------------
    
    def test_ticket_scan_success(self):
        response = self.client.post(
            reverse("scan_ticket_api", kwargs={"code": str(self.ticket_code)})
        )
        self.assertEqual(response.status_code, 200)
        
        self.ticket.refresh_from_db()
        self.assertTrue(self.ticket.is_used)
        
    #--------------------------------------
    # 2. Duplicate Scan Should Fail
    #--------------------------------------
    
    def test_ticket_scan_rejected(self):
        self.client.post(
            reverse("scan_ticket_api", kwargs={"code": str(self.ticket_code)})
        )
    
        response = self.client.post(
            reverse("scan_ticket_api", kwargs={"code": str(self.ticket_code)})
        )
        
        self.assertEqual(response.status_code, 400)
        self.ticket.refresh_from_db()
        self.assertTrue(self.ticket.is_used)
        
    
    #--------------------------------------
    # 3. Invalid Ticket
    #--------------------------------------
    
    def test_invalid_ticket_scan(self):
        invalid_code = uuid4()
        response = self.client.post(
            reverse("scan_ticket_api", kwargs={"code": str(invalid_code)})
        )
        self.assertEqual(response.status_code, 400)
        
    #-----------------------------------------
    # 4. Ticket Belongs to Different Artist
    #-----------------------------------------
    
    def test_ticket_wrong_artist(self):
    
        other_user = User.objects.create_user(
            username="other",
            password="password"
        )
        
        other_artist = Artist.objects.create(
            user=other_user,
            cart=None,
            bio="Other Artist",
            is_approved=True,
        )
        
        self.client.logout()
        other_user = User.objects.get(pk=other_user.pk)
        self.client.force_login(other_user)
        
        response = self.client.post(
            reverse("scan_ticket_api", kwargs={"code": str(self.ticket_code)})
        )
        self.assertEqual(response.status_code, 400)
        
        self.ticket.refresh_from_db()
        self.assertFalse(self.ticket.is_used)
        
    
    #--------------------------------------
    # 5. Direct Helper for Integration Test
    #--------------------------------------
    
    def test_checkin_helper_direct(self):
        returned_ticket = check_in_ticket(str(self.ticket_code), self.artist)
        
        self.assertEqual(returned_ticket.id, self.ticket.id)
        self.ticket.refresh_from_db()
        self.assertTrue(self.ticket.is_used)
        
        
    #--------------------------------------
    # 6. Helper rejects reused tickets
    #--------------------------------------
    
    def test_checkin_helper_duplicate(self):
    
        check_in_ticket(str(self.ticket_code), self.artist)
        
        with self.assertRaises(PretixCheckinError):
            check_in_ticket(self.ticket_code, self.artist)

