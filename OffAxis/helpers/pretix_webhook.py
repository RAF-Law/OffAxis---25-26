from __future__ import annotations

from dataclasses import dataclass

from django.core.cache import cache

from OffAxis.helpers.pretix_ticket_sync import sync_pretix_tickets_for_order

SUPPORTED_ACTIONS = {
    "pretix.event.order.placed",
    "pretix.event.order.paid",
}

_IDEMP_PREFIX = "pretix:webhook:seen:"


@dataclass(frozen=True)
class _OrderShim:
    code: str
    organizer: str
    event: str


def handle_pretix_webhook(payload: dict) -> None:
    action = payload.get("action")

    if action not in SUPPORTED_ACTIONS:
        raise ValueError(f"Unsupported Pretix action: {action}")

    notification_id = payload["notification_id"]
    organizer = payload["organizer"]
    event_slug = payload["event"]
    order_code = payload["code"]

    if notification_id:
        key = f"{_IDEMP_PREFIX}{notification_id}"
        if cache.get(key):
            return
        cache.set(key, True, timeout=60 * 60)

    if action != "pretix.event.order.paid":
        return

    if not order_code:
        raise ValueError("Missing order code in the Pretix webhook payload")

    sync_pretix_tickets_for_order(_OrderShim(order_code, organizer, event_slug))
