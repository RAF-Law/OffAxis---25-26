from __future__ import annotations

from django.conf import settings

from OffAxis.helpers.pretix_client import PretixClient, PretixAPIError
from OffAxis.helpers.pretix_logging import pretix_log
from OffAxis.models import Gig


class PretixGigMappingError(Exception):
    pass


def ensure_pretix_mapping_for_gig(gig: Gig) -> Gig:
    org = getattr(settings, "PRETIX_ORGANIZER", "")
    event = getattr(settings, "PRETIX_EVENT", "")

    if not org or not event:
        raise PretixGigMappingError(
            "Missing PRETIX_ORGANIZER / PRETIX_EVENT in settings."
        )

    if gig.pretix_item_id:
        return gig

    pretix_log(
        "info",
        "pretix.gig_mapping.start",
        message="Creating Pretix item for gig",
        organizer=org,
        pretix_event=event,
        extra={"gig_id": gig.id},
    )

    payload = {
        "name": {"en": gig.name(with_date=True)},
        "default_price": str(gig.full_price()),
        "active": True,
    }

    path = f"/api/v1/organizers/{org}/events/{event}/items/"
    client = PretixClient()

    try:
        data = client.post(path, json=payload)
    except PretixAPIError as e:
        pretix_log(
            "error",
            "pretix.gig_mapping.failed",
            message="Failed to create Pretix item for gig",
            organizer=org,
            pretix_event=event,
            extra={"gig_id": gig.id},
            exc=e,
        )
        raise PretixGigMappingError(str(e)) from e

    item_id = data.get("id")
    if not item_id:
        raise PretixGigMappingError(f"Unexpected Pretix item response: {data}")

    gig.pretix_item_id = int(item_id)
    gig.save(update_fields=["pretix_item_id"])

    pretix_log(
        "info",
        "pretix.gig_mapping.success",
        message="Pretix item mapped to gig",
        organizer=org,
        pretix_event=event,
        extra={"gig_id": gig.id, "pretix_item_id": gig.pretix_item_id},
    )

    return gig
