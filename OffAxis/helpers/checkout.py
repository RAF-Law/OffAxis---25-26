from ..models import OrderArtistTotal, CartCoupon, Order, OrderItem, PendingTransfer, OrderCoupon
import stripe
import os
from django.conf import settings
from django.utils import timezone
from datetime import timedelta
from decimal import Decimal

PLATFORM_FEE_PER_TICKET = Decimal(os.getenv("PLATFORM_FEE_PER_TICKET", "1.25"))


def calculate_artist_subtotal(items, coupon=None):
    subtotal = sum(
        (item.gig.price * item.quantity for item in items),
        Decimal("0.00")
    )

    if not coupon:
        return subtotal

    discount = Decimal("0.00")

    if coupon.type == "percentage":
        discount = subtotal * (coupon.num / Decimal("100"))

    else:
        discount = min(coupon.num, subtotal)

    return subtotal - discount


def get_price_at_purchase(cart_item, cart_items, coupon=None):
    # Here the base price does not include 1.25 transaction fee
    # Man last year's project's really handling the checkout calculation badly
    base_price = Decimal(cart_item.gig.price)

    if not coupon:
        return base_price + PLATFORM_FEE_PER_TICKET

    if cart_item.gig.artist != coupon.artist:
        return base_price + PLATFORM_FEE_PER_TICKET

    if coupon.coupon.type == "percentage":
        discount_multiplier = Decimal(1) - (Decimal(coupon.coupon.num) / Decimal(100))
        return max(base_price * discount_multiplier + PLATFORM_FEE_PER_TICKET, Decimal("0.00"))

    elif coupon.coupon.type == "value":
        artist_items = [
            item for item in cart_items
            if item.gig.artist == coupon.artist
        ]

        total_quantity = sum(item.quantity for item in artist_items)

        if total_quantity == 0:
            return base_price

        per_item_discount = Decimal(coupon.coupon.num) / Decimal(total_quantity)

        return max(base_price - per_item_discount + PLATFORM_FEE_PER_TICKET, Decimal("0.00"))

    return base_price + PLATFORM_FEE_PER_TICKET


def save_order_artist_totals(order, artist_totals):
    OrderArtistTotal.objects.filter(order=order).delete()

    for artist_id, amount in artist_totals.items():
        OrderArtistTotal.objects.create(
            order=order,
            artist_id=artist_id,
            amount=amount,
        )


def get_coupon_for_artist(cart):
    try:
        return CartCoupon.objects.get(
            cart=cart,
            coupon__is_active=True,
        ).coupon
    except CartCoupon.DoesNotExist:
        return None


def create_platform_payment_intent(cart, cart_items, customer_email, user=None):
    stripe.api_key = settings.STRIPE_SECRET_KEY

    grouped = {}
    for item in cart_items:
        grouped.setdefault(item.gig.artist, []).append(item)

    artist_totals = {}
    total = Decimal(0.0)

    for artist, items in grouped.items():
        coupon = get_coupon_for_artist(cart)

        if coupon and coupon.artist_id == artist.id:
            artist_gross = calculate_artist_subtotal(items, coupon)
        else:
            artist_gross = calculate_artist_subtotal(items, None)

        ticket_count = sum(item.quantity for item in items)
        platform_fee = ticket_count * PLATFORM_FEE_PER_TICKET

        artist_totals[artist.id] = artist_gross

        total += Decimal(artist_gross) + platform_fee

    if cart.donation:
        total += 1

    total_cents = int(round(total * 100))

    order = create_order_from_cart(user, cart, cart_items, total, customer_email)

    payment_intent = stripe.PaymentIntent.create(
        amount=total_cents,
        currency="gbp",
        automatic_payment_methods={"enabled": True},
        receipt_email=customer_email,
        metadata={
            "order_id": str(order.id),
        },
    )

    save_order_artist_totals(order, artist_totals)

    return payment_intent


def create_order_from_cart(req_user, cart, cart_items, total_amount, customer_email=""):
    order = Order.objects.create(
        user=req_user,
        cart=cart,
        total_amount=total_amount,
        status="pending",
        checkout_email=customer_email,
        donation=cart.donation
    )

    cart_coupon = (
        CartCoupon.objects
        .filter(cart=cart)
        .select_related("coupon")
        .first()
    )
    if cart_coupon:
        OrderCoupon.objects.create(order=order, artist=cart_coupon.artist, coupon=cart_coupon.coupon)

    order_items = []
    for cart_item in cart_items:
        price_at_purchase = get_price_at_purchase(cart_item, cart_items, cart_coupon)
        order_items.append(
            OrderItem(
                order=order,
                gig=cart_item.gig,
                quantity=cart_item.quantity,
                price_at_purchase=price_at_purchase,
                subtotal=price_at_purchase * cart_item.quantity,
            )
        )

    OrderItem.objects.bulk_create(order_items)

    return order


def refund_payment_intent(payment_intent_id: str):
    stripe.Refund.create(payment_intent=payment_intent_id)


def order_already_processed(order):
    return order.paid_at is not None or order.failed_at is not None


def order_is_paid(order):
    return order.paid_at is not None


def order_is_failed(order):
    return order.failed_at is not None


def mark_order_as_paid(order):
    if order.paid_at:
        return

    order.status = "paid"
    order.paid_at = timezone.now()
    order.failed_at = None
    order.failure_reason = None

    order.save(update_fields=["status", "paid_at", "failed_at", "failure_reason"])


def mark_order_as_failed(order, reason=None):
    if order.failed_at:
        return

    order.status = "failed"
    order.failed_at = timezone.now()
    order.failure_reason = reason

    order.save(update_fields=["status", "failed_at", "failure_reason"])


def distribute_funds_for_order(order, payment_intent):
    artist_totals = OrderArtistTotal.objects.filter(order=order)

    now = timezone.now()
    stripe_available_time = now + timedelta(days=7)

    for row in artist_totals:
        amount_cents = int(round(row.amount * 100))

        if amount_cents <= 0:
            continue
        # no immediate transfer, create pendingtransfers and do transfer periodically
        available_at = timezone.now() + timedelta(days=7)

        gigs = (
            order.orderitem_set
            .filter(gig__artist=row.artist)
            .values_list("gig__date", flat=True)
        )

        if gigs:
            latest_gig_date = max(gigs)
            gig_available_time = latest_gig_date + timedelta(days=1)
        else:
            gig_available_time = stripe_available_time

        available_at = max(stripe_available_time, gig_available_time)
        # delaying the transfer by creating pending stuff
        PendingTransfer.objects.get_or_create(
            order=order,
            artist=row.artist,
            defaults={
                "amount": amount_cents,
                "payment_intent_id": payment_intent["id"],
                "available_at": available_at,
            },
        )
