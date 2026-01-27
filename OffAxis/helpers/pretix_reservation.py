from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any

from django.conf import settings
from django.utils.dateparse import parse_datetime

from OffAxis.helpers.pretix_client import PretixClient, PretixAPIError
from OffAxis.models import Cart

class PretixReservationError(Exception):
    """Raised when we cannot preserve tickets in Pretix"""
    pass

@dataclass(frozen=True)
class PretixReservationResult:
    token: str
    expires_at: datetime
    
def _parse_expires_at(value: str) -> datetime:
    # Pretix returns ISO 8601 strings. Django helper handles character 'Z' and offsets.
    dt = parse_datetime(value)
    if not dt:
        raise PretixReservationError(f"Could not parse Pretix expires_at datetime: {value}")
    return dt

def reserve_cart_in_pretix(cart: Cart) -> PretixReservationResult:
    """ 
    Creates a Pretix cart positions for the current local cart.
    This will store the token and expiry on the cart model.
    """
    org = getattr(settings, "PRETIX_ORGANIZER", "")
    event = getattr(settings, "PRETIX_EVENT", "")
    if not org or not event:
        raise PretixReservationError("Pretix organizer/event is missing in settings (PRETIX_ORGANIZER / PRETIX_EVENT).")
        
    # if we already have a valid reservation, lets reuse it
    if cart.pretix_reservation_token and not cart.reservation_expired():
        return PretixReservationResult(
            token=cart.pretix_reservation_token,
            expires_at=cart.pretix_reservation_expires_at,
            )
            
    positions: list[dict[str, Any]] = []
    
    for cart_item in cart.cartitem_set.select_related("gig").all():
        gig = cart_item.gig
        
        if not getattr(gig, "pretix_item_id", None):
            raise PretixReservationError(f"Gig {gig.id} missing pretix_item_id_mapping.")
            
        for _ in range(cart_item.quantity):
            payload: dict[str, Any] = {"item": gig.pretix_item_id}
            if getattr(gig, "pretix_variation_id", None):
                payload["variation"] =  gig.pretix_variation_id
            positions.append(payload)
            
    if not positions:
        raise PretixReservationError("Cart is empty; There is nothing to reserve.")
    
    # The Pretix endpoint for cart/reservation positions
    path = f"/api/v1/organizers/{org}/events/{event}/cart/positions/"
    
    client = PretixClient()
    
    try:
        data = client.post(path, json={"positions": positions})
    except PretixAPIError as e:
        raise PretixReservationError(str(e)) from e
    
    token = data.get("token")
    expires_raw = data.get("expires")
    
    if not token or not expires_raw:
        raise PretixReservationError(f"Unexpected Pretix reservation response: {data}")
    
    expires_at = _parse_expires_at(expires_raw)
    cart.set_reservation(token=token, expires_at=expires_at)
    
    return PretixReservationResult(token=token, expires_at=expires_at)
    

    

