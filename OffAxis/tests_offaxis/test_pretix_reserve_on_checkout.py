# from decimal import Decimal
# from django.test import TestCase
# from django.urls import reverse
# from unittest.mock import patch
# from types import SimpleNamespace
# from django.contrib.auth.models import User
# from django.utils import timezone
# from OffAxis.models import Client, Cart, CartItem, Address, Venue, Artist, Gig


# class PretixReserveOnCheckoutTests(TestCase):
#     @patch("OffAxis.views.CheckoutProduct")
#     @patch("OffAxis.views.reserve_cart_in_pretix")
#     @patch("OffAxis.views.create_checkout_session")
#     def test_checkout_reserves_cart_before_stripe(
#         self,
#         mock_create_session,
#         mock_reserve,
#         mock_checkout_product,
#     ):
#         u = User.objects.create_user(username="a", email="a@test.com", password="pass")
#         cart = Cart.objects.create()
#         Client.objects.create(user=u, cart=cart)

#         address = Address.objects.create(
#             line_1="1 Test St",
#             line_2="",
#             country="GB",
#             city="Glasgow",
#             state_or_province="Scotland",
#             post_code="G1 1AA",
#         )
#         venue = Venue.objects.create(
#             name="Test Venue",
#             address=address,
#             description="desc",
#         )

#         artist_user = User.objects.create_user(
#             username="artist", email="artist@test.com", password="pass"
#         )
#         artist = Artist.objects.create(user=artist_user)

#         gig = Gig.objects.create(
#             artist=artist,
#             venue=venue,
#             date=timezone.now(),
#             price=Decimal("10.00"),
#             booking_fee=Decimal("1.25"),
#             capacity=100,
#             description="test gig",
#             stripe_product_id="prod_test_123",
#             pretix_item_id=123,
#             pretix_variation_id=None,
#             is_approved=True,
#         )

#         CartItem.objects.create(
#             cart=cart,
#             gig=gig,
#             quantity=1,
#             total_price=gig.full_price(),
#         )

#         # login & makesure the chceckout uses THIS cart
#         self.client.login(username="a", password="pass")
#         self.client.cookies["cart_id"] = str(cart.id)

#         mock_checkout_product.side_effect = lambda pid, qty: SimpleNamespace(
#             product_id=pid, quantity=qty
#         )
#         mock_create_session.return_value = SimpleNamespace(url="/fake")

#         # hit checkout
#         resp = self.client.get(reverse("checkout"))

#         mock_reserve.assert_called_once()
#         mock_create_session.assert_called_once()
#         self.assertEqual(resp.status_code, 302)
#         self.assertEqual(resp["Location"], "/fake")
