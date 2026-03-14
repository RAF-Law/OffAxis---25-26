from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Optional

from django.conf import settings

from OffAxis.helpers.pretix_client import PretixClient, PretixAPIError
from OffAxis.helpers.pretix_logging import pretix_log


class PretixTicketSyncError(Exception):
    """Raised when the ticket sync with Pretix fails."""


@dataclass(frozen=True)
class PretixTicketSyncResult:
    pretix_order_code: str
    positions_count: int
    raw: dict[str, Any]


def _org_event() -> tuple[str, str]:
    """Fetches the organizer and event from settigs."""
    org = getattr(settings, "PRETIX_ORGANIZER", "") or ""
    event = getattr(settings, "PRETIX_EVENT", "") or ""

    if not org or not event:
        raise PretixTicketSyncError(
            "Pretix organizer/event is missing in settings "
            "(PRETIX_ORGANIZER / PRETIX_EVENT)."
        )
    return org, event


def fetch_pretix_order(
    pretix_order_code: str,
    *,
    client: Optional[PretixClient] = None,
) -> dict[str, Any]:
    """Retreives order data from Pretix"""
    org, event = _org_event()
    client = client or PretixClient()

    path = f"/api/v1/organizers/{org}/events/{event}/orders/{pretix_order_code}/"

    return client.get(path)


def sync_tickets_for_pretix_order(
    pretix_order_code: str,
    *,
    local_order_id: Optional[str] = None,
    client: Optional[PretixClient] = None,
) -> PretixTicketSyncResult:
    """Syncs ticket data for a given Pretix order.
    Current implementation performs a read-only fetch for observability
    and returns metadata about the order positions.
    """

    org, event = _org_event()

    pretix_log(
        "info",
        "pretix.ticket_sync.start",
        message="Starting Pretix ticket sync",
        order_id=local_order_id,
        organizer=org,
        pretix_event=event,
        extra={"pretix_order_code": pretix_order_code},
    )

    try:
        data = fetch_pretix_order(pretix_order_code, client=client)

    except PretixAPIError as e:
        pretix_log(
            "error",
            "pretix.ticket_sync.failed",
            message="Pretix ticket sync failed",
            order_id=local_order_id,
            organizer=org,
            pretix_event=event,
            extra={"pretix_order_code": pretix_order_code},
            exc=e,
        )

        raise PretixTicketSyncError(str(e)) from e

    positions = data.get("positions") or []
    positions_count = len(positions)

    pretix_log(
        "info",
        "pretix.ticket_sync.success",
        message="Pretix ticket sync completed",
        order_id=local_order_id,
        organizer=org,
        pretix_event=event,
        extra={
            "pretix_order_code": pretix_order_code,
            "positions_count": positions_count,
        },
    )

    return PretixTicketSyncResult(
        pretix_order_code=pretix_order_code,
        positions_count=positions_count,
        raw=data,
    )
