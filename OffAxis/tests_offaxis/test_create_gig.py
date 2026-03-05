from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from django.core.files.uploadedfile import SimpleUploadedFile
from datetime import datetime, timezone

from OffAxis.models import Artist, Gig, Venue, Address, Client

MINIMAL_PNG = bytes([
    137, 80, 78, 71, 13, 10, 26, 10, 0, 0, 0, 13, 73, 72, 68, 82,
    0, 0, 0, 1, 0, 0, 0, 1, 8, 2, 0, 0, 0, 144, 119, 83, 222, 0,
    0, 0, 12, 73, 68, 65, 84, 120, 156, 99, 248, 255, 255, 63, 0, 5,
    254, 2, 254, 13, 239, 70, 184, 0, 0, 0, 0, 73, 69, 78, 68, 174,
    66, 96, 130
])


def make_image(name="test.png"):
    return SimpleUploadedFile(name, MINIMAL_PNG, content_type="image/png")


class CreateGigTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="testartist",
            email="testartist@example.com",
            password="StrongPass123!",
        )
        self.artist = Artist.objects.create(user=self.user, is_approved=True)
        self.client.force_login(self.user)

    def get_valid_post_data(self):
        return {
            "gig-date": "2026-06-01 19:00",
            "gig-price": "15.00",
            "gig-capacity": "200",
            "gig-description": "A great gig.",
            "gig-is_approved": "false",
            "address-line_1": "123 Test Street",
            "address-line_2": "Test Area",
            "address-city": "Glasgow",
            "address-state_or_province": "Scotland",
            "address-post_code": "G1 1AA",
            "address-country": "United Kingdom",
            "venue-name": "Test Venue",
            "venue-description": "A great venue.",
            "gig-gig_picture": make_image("gig.png"),
            "venue-venue_picture": make_image("venue.png"),
        }

    def create_existing_gig(self, venue_name="Test Venue", date=None):
        if date is None:
            date = datetime(2026, 6, 1, 19, 0, tzinfo=timezone.utc)
        address = Address.objects.create(
            line_1="123 Test Street",
            line_2="Test Area",
            city="Glasgow",
            state_or_province="Scotland",
            post_code="G1 1AA",
            country="United Kingdom",
        )
        venue = Venue.objects.create(
            name=venue_name,
            address=address,
            description="A great venue.",
        )
        return Gig.objects.create(
            artist=self.artist,
            venue=venue,
            date=date,
            price=15.00,
            capacity=200,
            description="A great gig.",
            booking_fee=1.25,
        )

    def test_create_gig_page_loads(self):
        response = self.client.get(reverse("create-gig", args=[self.artist.slug]))
        self.assertEqual(response.status_code, 200)

    def test_create_gig_page_hides_form_when_logged_out(self):
        self.client.logout()
        response = self.client.get(reverse("create-gig", args=[self.artist.slug]))
        self.assertNotContains(response, "gig-form-submit-button")

    def test_non_artist_user_cannot_see_form(self):
        other_user = User.objects.create_user(
            username="otheruser",
            email="other@example.com",
            password="StrongPass123!",
        )
        Client.objects.create(user=other_user)
        self.client.force_login(other_user)
        response = self.client.get(reverse("create-gig", args=[self.artist.slug]))
        self.assertNotContains(response, "gig-form-submit-button")

    def test_valid_form_submission_creates_gig(self):
        response = self.client.post(
            reverse("create-gig", args=[self.artist.slug]),
            data=self.get_valid_post_data(),
        )
        self.assertEqual(response.status_code, 302)
        self.assertEqual(Gig.objects.count(), 1)

    def test_valid_form_submission_creates_venue(self):
        self.client.post(
            reverse("create-gig", args=[self.artist.slug]),
            data=self.get_valid_post_data(),
        )
        self.assertEqual(Venue.objects.count(), 1)

    def test_valid_form_submission_creates_address(self):
        self.client.post(
            reverse("create-gig", args=[self.artist.slug]),
            data=self.get_valid_post_data(),
        )
        self.assertEqual(Address.objects.count(), 1)

    def test_valid_form_redirects_to_artist_page(self):
        response = self.client.post(
            reverse("create-gig", args=[self.artist.slug]),
            data=self.get_valid_post_data(),
        )
        self.assertRedirects(response, reverse("artist", args=[self.artist.slug]))

    def test_missing_date_fails(self):
        data = self.get_valid_post_data()
        data.pop("gig-date")
        self.client.post(reverse("create-gig", args=[self.artist.slug]), data=data)
        self.assertEqual(Gig.objects.count(), 0)

    def test_missing_price_fails(self):
        data = self.get_valid_post_data()
        data.pop("gig-price")
        self.client.post(reverse("create-gig", args=[self.artist.slug]), data=data)
        self.assertEqual(Gig.objects.count(), 0)

    def test_missing_capacity_fails(self):
        data = self.get_valid_post_data()
        data.pop("gig-capacity")
        self.client.post(reverse("create-gig", args=[self.artist.slug]), data=data)
        self.assertEqual(Gig.objects.count(), 0)

    def test_missing_venue_name_fails(self):
        data = self.get_valid_post_data()
        data.pop("venue-name")
        self.client.post(reverse("create-gig", args=[self.artist.slug]), data=data)
        self.assertEqual(Gig.objects.count(), 0)

    def test_missing_address_line_1_fails(self):
        data = self.get_valid_post_data()
        data.pop("address-line_1")
        self.client.post(reverse("create-gig", args=[self.artist.slug]), data=data)
        self.assertEqual(Gig.objects.count(), 0)

    def test_missing_gig_picture_fails(self):
        data = self.get_valid_post_data()
        data.pop("gig-gig_picture")
        self.client.post(reverse("create-gig", args=[self.artist.slug]), data=data)
        self.assertEqual(Gig.objects.count(), 0)

    def test_missing_venue_picture_fails(self):
        data = self.get_valid_post_data()
        data.pop("venue-venue_picture")
        self.client.post(reverse("create-gig", args=[self.artist.slug]), data=data)
        self.assertEqual(Gig.objects.count(), 0)

    def test_gig_is_linked_to_correct_artist(self):
        self.client.post(
            reverse("create-gig", args=[self.artist.slug]),
            data=self.get_valid_post_data(),
        )
        gig = Gig.objects.first()
        self.assertIsNotNone(gig)
        self.assertEqual(gig.artist, self.artist)

    def test_gig_is_not_approved_on_creation(self):
        self.client.post(
            reverse("create-gig", args=[self.artist.slug]),
            data=self.get_valid_post_data(),
        )
        gig = Gig.objects.first()
        self.assertIsNotNone(gig)
        self.assertFalse(gig.is_approved)

    def test_staff_user_can_create_gig(self):
        staff_user = User.objects.create_user(
            username="staffuser",
            email="staff@example.com",
            password="StrongPass123!",
            is_staff=True,
        )
        self.client.force_login(staff_user)
        self.client.post(
            reverse("create-gig", args=[self.artist.slug]),
            data=self.get_valid_post_data(),
        )
        self.assertEqual(Gig.objects.count(), 1)

    def test_venue_conflict_same_time_blocks_submission(self):
        self.create_existing_gig(venue_name="Test Venue", date=datetime(2026, 6, 1, 19, 0, tzinfo=timezone.utc))
        response = self.client.post(
            reverse("create-gig", args=[self.artist.slug]),
            data=self.get_valid_post_data(),
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(Gig.objects.count(), 1)
        self.assertContains(response, "A gig is already scheduled at this venue on this date.")

    def test_venue_conflict_within_5_hours_blocks_submission(self):
        self.create_existing_gig(venue_name="Test Venue", date=datetime(2026, 6, 1, 17, 0, tzinfo=timezone.utc))
        response = self.client.post(
            reverse("create-gig", args=[self.artist.slug]),
            data=self.get_valid_post_data(),
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(Gig.objects.count(), 1)
        self.assertContains(response, "A gig is already scheduled at this venue on this date.")

    def test_venue_conflict_outside_5_hours_allows_submission(self):
        self.create_existing_gig(venue_name="Test Venue", date=datetime(2026, 6, 1, 8, 0, tzinfo=timezone.utc))
        response = self.client.post(
            reverse("create-gig", args=[self.artist.slug]),
            data=self.get_valid_post_data(),
        )
        self.assertRedirects(response, reverse("artist", args=[self.artist.slug]))
        self.assertEqual(Gig.objects.count(), 2)

    def test_venue_conflict_different_venue_allows_submission(self):
        self.create_existing_gig(venue_name="Different Venue", date=datetime(2026, 6, 1, 19, 0, tzinfo=timezone.utc))
        response = self.client.post(
            reverse("create-gig", args=[self.artist.slug]),
            data=self.get_valid_post_data(),
        )
        self.assertRedirects(response, reverse("artist", args=[self.artist.slug]))
        self.assertEqual(Gig.objects.count(), 2)

    def test_venue_conflict_case_insensitive(self):
        self.create_existing_gig(venue_name="test venue", date=datetime(2026, 6, 1, 19, 0, tzinfo=timezone.utc))
        response = self.client.post(
            reverse("create-gig", args=[self.artist.slug]),
            data=self.get_valid_post_data(),
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(Gig.objects.count(), 1)
        self.assertContains(response, "A gig is already scheduled at this venue on this date.")
