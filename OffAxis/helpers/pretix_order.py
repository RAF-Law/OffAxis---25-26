from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Optional

from django.conf import settings

from OffAxis.helpers.pretix_client import PretixClient, PretixAPIError
from OffAxis.helpers.pretix_reservation import reserve_cart_in_pretix, PretixReservationError
from OffAxis.models import Cart


class PretixOrderError(Exception):
    """Raised when we cannot create an order in Pretix."""


@dataclass(frozen=True)
class PretixOrderResult:
    code: str
    status: str
    url: Optional[str]
    raw: dict[str, Any]


def _org_event() -> tuple[str, str]:
    org = getattr(settings, "PRETIX_ORGANIZER", "") or ""
    event = getattr(settings, "PRETIX_EVENT", "") or ""
    if not org or not event:
        raise PretixOrderError(
            "Pretix organizer/event missing in settings"
            "(PRETIX_ORGANIZER / PRETIX_EVENT)."
        )
    return org, event


def create_pretix_order_from_cart(
    cart: Cart,
    *,
    email: str,
    locale: str = "en",
    sales_channel: str = "web",
    client: Optional[PretixClient] = None,
) -> PretixOrderResult:

    org, event = _org_event()
    client = client or PretixClient()

    # Ensure we have a valid reservation token to consume
    try:
        if (not cart.pretix_reservation_token) or cart.reservation_expired():
            reserve_cart_in_pretix(cart)
    except PretixReservationError as e:
        raise PretixOrderError(str(e)) from e

    token = cart.pretix_reservation_token
    if not token:
        raise PretixOrderError("Cart reservation token missing; cannot create Pretix order.")

    # Build the Pretix positions (Pretix expects one position per ticket; no quantity field)
    positions: list[dict[str, Any]] = []

    for cart_item in cart.cartitem_set.select_related("gig").all():
        gig = cart_item.gig
        if not getattr(gig, "pretix_item_id", None):
            raise PretixOrderError(f"Gig {gig.id} missing pretix_item_id mapping.")

        for _ in range(cart_item.quantity):
            pos: dict[str, Any] = {"item": int(gig.pretix_item_id)}
            if getattr(gig, "pretix_variation_id", None) is not None:
                pos["variation"] = int(gig.pretix_variation_id)
            positions.append(pos)
    if not positions:
        raise PretixOrderError("Cart is empty: nothiing to order.")

    path = f"/api/v1/organizers/{org}/events/{event}/orders/"
    payload: dict[str, Any] = {
        "email": email,
        "locale": locale,
        "sales_channel": sales_channel,
        # we are taking payments in stripe, so Pretix should not run its own payment flow
        "payment_provider": "manual",
        "positions": positions,
        # consume reserved cart positions only if order creation is successful.
        "consume_carts": [token],
        "send_mail": False,
    }

    try:
        data = client.post(path, json=payload)
    except PretixAPIError as e:
        raise PretixOrderError(str(e)) from e
    code = data.get("code")
    status = data.get("status")
    url = data.get("url")
    if not code or not status:
        raise PretixOrderError(f"Unexpected Pretix order response: {data}")
    return PretixOrderResult(code=code, status=status, url=url, raw=data)
