from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any

from django.conf import settings
from django.utils.dateparse import parse_datetime


from OffAxis.helpers.pretix_client import PretixAPIError, PretixClient
from OffAxis.helpers.pretix_logging import pretix_log
from OffAxis.helpers.pretix_ticket_sync import _org_event
from OffAxis.models import Order


class PretixReservationError(Exception):
    """Raised when we cannot preserve tickets in Pretix"""


@dataclass(frozen=True)
class PretixReservationResult:
    token: str
    expires_at: datetime


def _parse_expires_at(value: str) -> datetime:
    # Pretix returns ISO 8601 strings. Django helper handles character 'Z' and offsets.
    dt = parse_datetime(value)
    if not dt:
        raise PretixReservationError(
            f"Could not parse Pretix expires_at datetime: {value}"
        )
    return dt


def reserve_order_in_pretix(order: Order) -> PretixReservationResult:
    """
    Creates a Pretix cart positions for the current local cart.
    This will store the token and expiry on the cart model.
    """
    org = getattr(settings, "PRETIX_ORGANIZER", "") or ""
    event = getattr(settings, "PRETIX_EVENT", "") or ""

    pretix_log(  # log pretix reservation start
        "info",
        "pretix.reservation.start",
        message="Starting Pretix reservation.",
        order_id=order.id,
        organizer=org,
        pretix_event=event,
    )

    if not org or not event:
        raise PretixReservationError(
            "Pretix organizer/event is missing in settings (PRETIX_ORGANIZER / PRETIX_EVENT)."
        )

    # if we already have a valid reservation, lets reuse it
    if order.pretix_reservation_token and not order.reservation_expired():
        return PretixReservationResult(
            token=order.pretix_reservation_token,
            expires_at=order.pretix_reservation_expires_at,
        )

    positions: list[dict[str, Any]] = []

    for order_item in order.orderitem_set.select_related("gig").all():
        gig = order_item.gig

        if not getattr(gig, "pretix_item_id", None):
            raise PretixReservationError(
                f"Gig {gig.id} missing pretix_item_id_mapping."
            )

        for _ in range(order_item.quantity):
            payload: dict[str, Any] = {
                "item": int(gig.pretix_item_id),
                "price": str(gig.full_price())
            }
            if getattr(gig, "pretix_variation_id", None) is not None:
                payload["variation"] = int(gig.pretix_variation_id)
            positions.append(payload)

    if not positions:
        raise PretixReservationError("Order is empty; There is nothing to reserve.")

    # The Pretix endpoint for cart/reservation positions
    path = f"/api/v1/organizers/{org}/events/{event}/cartpositions/"
    client = PretixClient()
    
    token = None
    expires_raw = None

    try:
        for position in positions:
            data = client.post(path, json=position)
            if token is None:
                token = (
                    data.get("cart_id")
                    or data.get("token")
                    or data.get("reservation_token")
                )
                expires_raw = data.get("expires") or data.get("expires_at")
    except PretixAPIError as e:
        pretix_log(  # log failed reservation
            "error",
            "pretix.reservation.failed",
            message="Pretix reservation failed.",
            order_id=order.id,
            organizer=org,
            pretix_event=event,
            exc=e,
        )
        raise PretixReservationError(str(e)) from e
        
    if not token or not expires_raw:
        raise PretixReservationError(f"Unexpected Pretix reservation response: missing token/expires.")
    
    expires_at = _parse_expires_at(expires_raw)
    order.set_reservation(token=token, expires_at=expires_at)
    
    pretix_log(  # log successful reservation
        "info",
        "pretix.reservation.success",
        message="Pretix reservation created.",
        order_id=order.id,
        organizer=org,
        pretix_event=event,
        extra={"token_present": bool(token)},
    )

    return PretixReservationResult(token=token, expires_at=expires_at)

def reserve_cart_in_pretix(cart, *, client=None):
    from OffAxis.models import CartItem
    
    client = client or PretixClient()
    org, event = _org_event()
    
    cart_items = CartItem.objects.filter(cart=cart).select_related("gig")
    positions = []
    
    for item in cart_items:
        gig = item.gig
        
        if not item.gig.pretix_item_id:
            raise PretixReservationError(f"Gig {item.gig.id} is missing a Pretix item mapping.")
        for _ in range(item.quantity):
            payload = {
                "item": int(gig.pretix_item_id),
                "price": str(gig.full_price()),
        }
        if gig.pretix_variation_id is not None:
            payload["variation"] = int(gig.pretix_variation_id)
        positions.append(payload)
        
    if not positions:
        raise PretixReservationError("Cart is empty; there is nothing to reserve.")
            
    path = f"/api/v1/organizers/{org}/events/{event}/cartpositions/"
    
    token = None
    expires = None
    try:
        for position in positions:
            data = client.post(path, json=position)
            if token is None:
                token = (
                    data.get("cart_id")
                    or data.get("token")
                    or data.get("reservation_token")
                )
                expires = data.get("expires") or data.get("expires_at")
    except PretixAPIError as e:
        raise PretixReservationError(str(e)) from e
    
    try:
        data = client.post(path, json=positions)
    except PretixAPIError as e:
        raise PretixReservationError(str(e)) from e
    
    if not token or not expires:
        raise PretixReservationError(f"Unexpected Pretix reservation response: {data}")
        
    expires_at = parse_datetime(expires) if isinstance(expires, str) else expires
    
    cart.set_pretix_reservation(token, expires_at)
    
    return {
        "token": token,
        "expires": expires,
    }
