from unittest.mock import MagicMock

from django.conf import settings
from django.test import SimpleTestCase

from OffAxis.helpers.pretix_catalogue import PretixCatalogue, TicketOption


class PretixCatalogueTest(SimpleTestCase):
    def setUp(self):
        settings.PRETIX_ORGANIZER = "demo-org"
        settings.PRETIX_EVENT = "demo-event"

    def test_list_ticket_options_flattens_items_and_variations(self):
        mock_client = MagicMock()

        # First Call: Items Endpoint
        mock_client.get.side_effect = [
            {
                "results": [
                    {
                        "id": 1,
                        "name": {"en": "Standard"},
                        "active": True,
                        "default_price": "10.00",
                    },
                    {
                        "id": 2,
                        "name": {"en": "VIP"},
                        "active": True,
                        "default_price": "20.00",
                    },
                ]
            },
            # Second Call: Variations for item 1 (has 2 variations)
            {
                "results": [
                    {"id": 11, "value": {"en": "Early Bird"}, "active": True},
                    {"id": 12, "value": {"en": "Regular"}, "active": True},
                ]
            },
            # Third Call: Variations for item 2 (no variations)
            {"results": []},
        ]

        cat = PretixCatalogue(client=mock_client)
        options = cat.list_ticket_options()

        # we expect two options from standard variations and 1 option from VIP (no variations)
        self.assertEqual(len(options), 3)
        self.assertTrue(all(isinstance(o, TicketOption) for o in options))

        # check one variation option
        std_early = options[0]
        self.assertEqual(std_early.item_id, 1)
        self.assertEqual(std_early.variation_id, 11)
        self.assertEqual(std_early.item_name, "Standard")

        # check the non-variation item option exists
        vip = [o for o in options if o.item_id == 2][0]
        self.assertIsNone(vip.variation_id)
        self.assertEqual(vip.item_name, "VIP")
