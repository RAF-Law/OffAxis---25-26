from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Optional

from django.conf import settings

from OffAxis.helpers.pretix_client import PretixAPIError, PretixClient
from OffAxis.helpers.pretix_logging import pretix_log
from OffAxis.helpers.pretix_reservation import (
    PretixReservationError,
    reserve_order_in_pretix,
)
from OffAxis.models import Order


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


def create_pretix_order_from_order(
    order: Order,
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
        if (not order.pretix_reservation_token) or order.reservation_expired():
            reserve_order_in_pretix(order)
    except PretixReservationError as e:
        raise PretixOrderError(str(e)) from e

    token = order.pretix_reservation_token
    if not token:
        raise PretixOrderError(
            "Cart reservation token missing; cannot create Pretix order."
        )

    # Build the Pretix positions (Pretix expects one position per ticket; no quantity field)
    positions: list[dict[str, Any]] = []

    for order_item in order.orderitem_set.select_related("gig").all():
        gig = order_item.gig
        if not getattr(gig, "pretix_item_id", None):
            raise PretixOrderError(f"Gig {gig.id} missing pretix_item_id mapping.")

        for _ in range(order_item.quantity):
            pos: dict[str, Any] = {"item": int(gig.pretix_item_id)}
            if getattr(gig, "pretix_variation_id", None) is not None:
                pos["variation"] = int(gig.pretix_variation_id)
            positions.append(pos)
    if not positions:
        raise PretixOrderError("Order is empty: nothing to order.")

    pretix_log(  # log order creation
        "info",
        "pretix.order_create.start",
        message="Creating Pretix order from local order",
        order_id=order.id,
        organizer=org,
        pretix_event=event,
        extra={"sales_channel": sales_channel, "positions_count": len(positions)},
    )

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
        pretix_log(  # log order creation: failure
            "error",
            "pretix.order_create.failed",
            message="Pretix order creation failed",
            order_id=order.id,
            organizer=org,
            pretix_event=event,
            extra={"sales_channel": sales_channel, "positions_count": len(positions)},
            exc=e,
        )
        raise PretixOrderError(str(e)) from e
    code = data.get("code")
    status = data.get("status")
    url = data.get("url")
    if not code or not status:
        raise PretixOrderError(f"Unexpected Pretix order response: {data}")
    pretix_log(  # log order creation: success
        "info",
        "pretix.order_create.success",
        message="Pretix order created.",
        order_id=order.id,
        order_code=code,
        organizer=org,
        pretix_event=event,
        extra={"pretix_status": status},
    )
    return PretixOrderResult(code=code, status=status, url=url, raw=data)


def create_pretix_order_from_cart(cart, *, email=None, client=None):
    from OffAxis.models import CartItem
    client = client or PretixClient()
    org, event = _org_event()

    if (not cart.pretix_reservation_token) or cart.reservation_expired():
        raise PretixOrderError("Pretix reservation is missing or expired. Reserve the cart before creating an order.")
    positions = []
    for cart_item in CartItem.objects.filter(cart=cart).select_related("gig"):
        gig = cart_item.gig
        if not gig.pretix_item_id:
            raise PretixOrderError(f"Gig {gig.id} is missing the pretix_item_id mapping.")
        for _ in range(cart_item.quantity):
            position = {"item": gig.pretix_item_id}
            if gig.pretix_variation_id is not None:
                position["variation"] = gig.pretix_variation_id
            positions.append(position)
    payload = {
        "email": email or "",
        "positions": positions,
        "status": "n",
        "testmode": False,
        "require_approval": False,
        "consume_carts": [cart.pretix_reservation_token],
        "send_mail": False,
    }

    path = f"/api/v1/organizers/{org}/events/{event}/orders/"

    try:
        data = client.post(
            path,
            json=payload,
            params={"cart_id": cart.pretix_reservation_token},
        )
    except PretixAPIError as e:
        raise PretixOrderError(str(e)) from e

    return PretixOrderResult(
        code=data.get("code", ""),
        status=data.get("status", ""),
        url=data.get("url"),
        raw=data,
    )


def mark_pretix_order_as_paid(
    pretix_order_code: str,
    *,
    client: Optional[PretixClient] = None,
) -> None:

    org, event = _org_event()
    client = client or PretixClient()

    pretix_log(
        "info",
        "pretix.order_mark_paid.start",
        message="Marking Pretix order as paid",
        organizer=org,
        pretix_event=event,
        order_code=pretix_order_code,
    )

    path = f"/api/v1/organizers/{org}/events/{event}/orders/{pretix_order_code}/mark_paid/"

    try:
        data = client.post(path, json={"send_email": True})
    except PretixAPIError as e:
        pretix_log(
            "error",
            "pretix.order_mark_paid.failed",
            message="Failed to mark Pretix order as paid",
            organizer=org,
            pretix_event=event,
            order_code=pretix_order_code,
            exc=e,
        )
        raise PretixOrderError(str(e)) from e

    pretix_log(
        "info",
        "pretix.order_mark_paid.success",
        message="Pretix order marked as paid",
        organizer=org,
        pretix_event=event,
        order_code=pretix_order_code,
    )
