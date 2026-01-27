from django.test import TestCase
from unittest.mock import patch, MagicMock
from django.contrib.auth.models import User
from OffAxis.models import Client, Cart

from OffAxis.helpers.stripe_webhook import handle_checkout_session_completed


class PretixClearOnWebhookTests(TestCase):
    @patch("OffAxis.helpers.stripe_webhook.send_ticket_email")
    @patch("OffAxis.helpers.stripe_webhook.qrcode.make")
    @patch("OffAxis.helpers.stripe_webhook.stripe.checkout.Session.retrieve")
    @patch("OffAxis.helpers.stripe_webhook.stripe.checkout.Session.list_line_items")
    def test_webhook_clears_cart_reservation (
        self, mock_list_line_items, mock_retrieve, mock_qr, mock_send_email
                                              ):
                                              
                                              u = User.objects.create_user(username="a", email="a@test.com", password="pass")
                                              cart = Cart.objects.create(pretix_reservation_token="tok", pretix_reservation_expires_at="2030-01-01T00:00:00Z")
                                              client = Client.objects.create(user=u, cart=cart)
                                              
                                              # fake stripe event/session
                                              session = MagicMock()
                                              session.id = "cs_test"
                                              session.customer_email = "a@test.com"
                                              session.customer_details = MagicMock()
                                              session.customer_details.email = "a@test.com"
                                              session.customer_details.name = "A"
                                              session.customer_details.address = MagicMock()
                                              session.customer_details.address.postal_code = "G1"
                                              session.customer_details.address.country = "GB"
                                              
                                              event = MagicMock()
                                              event.data.object = session
                                              
                                              # fake line items
                                              li = MagicMock()
                                              li.quantity = 1
                                              li.price = MagicMock()
                                              li.price.product = "prod_x"
                                              li.price.unit_amount_decimal ="100"
                                              mock_list_line_items.return_value.data = [li]
                                              
                                              # fake breakdown
                                              breakdown = MagicMock()
                                              breakdown.discounts = []
                                              mock_retrieve.return_value.total_details.breakdown = breakdown
                                              
                                              handle_checkout_session_completed(event)
                                              
                                              cart.refresh_from_db()
                                              self.assertIsNone(cart.pretix_reservation_token)
                                              self.assertIsNone(cart.pretix_reservation_expires_at)
                                              
