from __future__ import annotations
from typing import Any

from django.conf import settings

from OffAxis.helpers.pretix_client import PretixClient, PretixAPIError
from OffAxis.models import Gig


class PretixGigSyncError(Exception):
    pass


def ensure_pretix_item_for_gig(gig: Gig) -> int:
    if gig.pretix_item_id:
        return int(gig.pretix_item_id)

    client = PretixClient()

    org = settings.PRETIX_ORGANIZER
    event = settings.PRETIX_EVENT

    item_name = gig.name(with_city=True, with_date=True)
    item_price = gig.full_price()

    item_payload: dict[str, Any] = {
        "name": {"en": str(item_name)},
        "active": True,
        "admission": True,
        "default_price": str(item_price),
    }

    try:
        item = client.post(
            f"/api/v1/organizers/{org}/events/{event}/items/",
            json=item_payload,
        )
        item_id = int(item["id"])

        gig.pretix_item_id = item_id
        gig.save(update_fields=["pretix_item_id"])

        quota_payload: dict[str, Any] = {
            "name": {f"{item_name} capacity"},
            "size": int(gig.capacity),
            "items": [item_id],
        }
        client.post(
            f"/api/v1/organizers/{org}/events/{event}/quotas/",
            json=quota_payload,
        )

        return item_id

    except PretixAPIError as e:
        raise PretixGigSyncError(
            f"Pretix sync failed for gig {gig.id}: {e}"
        ) from e
