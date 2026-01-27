from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from OffAxis.models import Artist, Client


class RegistrationFlowTests(TestCase):
    def test_register_creates_client_and_logs_in(self):
        response = self.client.post(
            reverse("register"),
            data={
                "username": "newclient",
                "email": "newclient@example.com",
                "password": "StrongPass123!",
                "confirm_password": "StrongPass123!",
            },
        )

        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.headers.get("Location"), "/")

        user = User.objects.get(username="newclient")
        self.assertTrue(Client.objects.filter(user=user).exists())
        self.assertFalse(Artist.objects.filter(user=user).exists())

        self.assertEqual(int(self.client.session["_auth_user_id"]), user.id)

    def test_client_can_apply_to_become_artist(self):
        user = User.objects.create_user(
            username="client1",
            email="client1@example.com",
            password="StrongPass123!",
        )
        Client.objects.create(user=user)
        self.client.force_login(user)

        response = self.client.post(reverse("become_artist"))

        self.assertEqual(response.status_code, 302)

        artist = Artist.objects.get(user=user)
        self.assertFalse(artist.is_approved)
        expected_redirect = reverse("add_social_link", kwargs={"slug": artist.slug})
        self.assertEqual(response.headers.get("Location"), expected_redirect)

    def test_become_artist_requires_login(self):
        response = self.client.get(reverse("become_artist"))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("become_artist"), response.headers.get("Location", ""))
