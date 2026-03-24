from OffAxis.models import Artist, Order
from OffAxis.helpers.pretix_order import (
    create_pretix_order_from_order,
    PretixOrderError,
    mark_pretix_order_as_paid,
)
from OffAxis.helpers.pretix_reservation import (
    reserve_order_in_pretix,
    PretixReservationError,
)
from OffAxis.helpers.checkout import (
    distribute_funds_for_order,
    mark_order_as_failed,
    mark_order_as_paid,
    order_already_processed,
    refund_payment_intent,
)


def handle_account_updated(event):
    account = event["data"]["object"]
    stripe_account_id = account["id"]

    artist = Artist.objects.filter(stripe_account_id=stripe_account_id).first()

    if artist and account.get("details_submitted"):
        artist.onboarded = True
        artist.save()


def handle_payment_intent_succeeded(event):
    pi = event["data"]["object"]
    order_id = pi["metadata"]["order_id"]
    order = Order.objects.get(id=order_id)

    if order_already_processed(order):
        print("Order already processed")
        return

    # distribute_funds_for_order(order, pi)
    # mark_order_as_paid(order)

    try:
        reserve_order_in_pretix(order)
        distribute_funds_for_order(order, pi)
        mark_order_as_paid(order)

        pretix_result = create_pretix_order_from_order(
            order,
            email=order.checkout_email,
        )
        mark_pretix_order_as_paid(pretix_result.code)

    except (PretixReservationError, PretixOrderError) as e:
        mark_order_as_failed(order, str(e))
        refund_payment_intent(pi["id"])
        return
