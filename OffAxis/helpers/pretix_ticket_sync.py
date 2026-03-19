from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from typing import Any, Optional

from django.conf import settings
from django.contrib.auth.models import User
from OffAxis.helpers.emails import send_ticket_email
from OffAxis.helpers.pretix_client import PretixClient, PretixAPIError
from OffAxis.helpers.pretix_logging import pretix_log


class PretixTicketSyncError(Exception):
    """Raised when the ticket sync with Pretix fails."""


@dataclass(frozen=True)
class PretixTicketSyncResult:
    pretix_order_code: str
    positions_count: int
    raw: dict[str, Any]


def _org_event(
    organizer: Optional[str] = None,
    event: Optional[str] = None,) -> tuple[str, str]:
    """Fetches the organizer and event from settigs; Resolve Pretix organizer/event from explicit values or Django settings."""
    org = organizer or getattr(settings, "PRETIX_ORGANIZER", "") or ""
    evt = event or getattr(settings, "PRETIX_EVENT", "") or ""

    if not org or not evt:
        raise PretixTicketSyncError(
            "Pretix organizer/event is missing in settings "
            "(expected explicit values or PRETIX_ORGANIZER / PRETIX_EVENT settings)."
        )
    return org, evt


def fetch_pretix_order(
    pretix_order_code: str,
    *,
    organizer: Optional[str] = None,
    event: Optional[str] = None,
    client: Optional[PretixClient] = None,
) -> dict[str, Any]:
    """Retreives order data from Pretix"""
    org, evt = _org_event(organizer, event)
    client = client or PretixClient()

    path = f"/api/v1/organizers/{org}/events/{evt}/orders/{pretix_order_code}/"
    return client.get(path)


def sync_tickets_for_pretix_order(
    pretix_order_code: str,
    *,
    organizer: Optional[str] = None,
    event: Optional[str] = None,
    local_order_id: Optional[str] = None,
    client: Optional[PretixClient] = None,
) -> PretixTicketSyncResult:
    """Fetch Pretix order data and return sync metadata."""

    org, evt = _org_event(organizer, event)

    pretix_log(
        "info",
        "pretix.ticket_sync.start",
        message="Starting Pretix ticket sync",
        order_id=local_order_id,
        organizer=org,
        pretix_event=evt,
        extra={"pretix_order_code": pretix_order_code},
    )

    try:
        data = fetch_pretix_order(
            pretix_order_code,
            organizer=org,
            event=evt,
            client=client
        )
    except PretixAPIError as e:
        pretix_log(
            "error",
            "pretix.ticket_sync.failed",
            message="Pretix ticket sync failed",
            order_id=local_order_id,
            organizer=org,
            pretix_event=evt,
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
        pretix_event=evt,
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
    
def sync_pretix_tickets_for_order(order):
    from OffAxis.models import Gig, Ticket
    
    order_code = getattr(order, "code", None)
    organizer = getattr(order, "organizer", None)
    event = getattr(order, "event", None)
    
    if not order_code:
        return
        
    try:
        data = fetch_pretix_order(
            order_code,
            organizer=organizer,
            event=event,
        )
    except (PretixTicketSyncError, PretixAPIError):
        return
    
    if data.get("status") != "p":
        return
    
    buyer_email = data.get("email")
    positions = data.get("positions", [])
    
    for position in positions:
        secret = position.get("secret")
        if not secret:
            continue
        
        if Ticket.objects.filter(qr_code_data=secret).exists():
            continue
            
        item_id = position.get("item")
        if item_id is None:
            continue
        try:
            item_id = int(item_id)
        except (TypeError, ValueError):
            continue
        
        gig = Gig.objects.filter(pretix_item_id=item_id).first()
        if not gig:
            continue
            
        attendee_email = position.get("attendee_email") or buyer_email
        attendee_name = position.get("attendee_name") or ""

        client_obj = None
        if attendee_email:
            try:
                user = User.objects.get(email__iexact=attendee_email)
                client_obj = getattr(user, "client", None)
            except User.DoesNotExist:
                pass
        if Ticket.objects.filter(qr_code_data=secret).exists():
            continue
            
        ticket = Ticket.objects.create(
            gig=gig,
            user=client_obj,
            checkout_email=attendee_email or "",
            checkout_name=attendee_name,
            checkout_postcode="",
            checkout_country="",
            purchase_price=Decimal(str(gig.full_price())),
            discount_used="",
            qr_code_data=secret,
        )
        
        if ticket.checkout_email:
            try:
               send_ticket_email(ticket)
            except Exception as e:
                print(f"Failed to send ticket email for ticket {ticket.id}: {e}")
