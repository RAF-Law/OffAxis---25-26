from decimal import Decimal, ROUND_HALF_UP
from ..models import CartItem
from OffAxis.helpers.coupon_validation import validate_cart_coupon
import os

PLATFORM_FEE_PER_TICKET = Decimal(os.getenv("PLATFORM_FEE_PER_TICKET", "1.25"))


def format_money(value: Decimal):
    return value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def calculate_coupon_total(cart):
    cart_items = CartItem.objects.filter(cart=cart)

    subtotal = Decimal("0.00")
    discount = Decimal("0.00")
    transaction_fee = Decimal("0.00")
    remaining_discount = Decimal("0.00")

    cart_coupon = validate_cart_coupon(cart)
    if cart_coupon:
        coupon = cart_coupon.coupon
        if coupon.type != "percentage":
            remaining_discount = coupon.num

    for item in cart_items:
        price = item.gig.price * item.quantity
        subtotal += price
        transaction_fee += Decimal(PLATFORM_FEE_PER_TICKET) * item.quantity

        if cart_coupon and item.gig.artist_id == cart_coupon.artist_id:
            coupon = cart_coupon.coupon

            if coupon.type == "percentage":
                discount += price * (coupon.num / Decimal("100"))

            else:
                if remaining_discount > 0:
                    applied = min(remaining_discount, price)
                    discount += applied
                    remaining_discount -= applied

    discount = min(discount, subtotal)

    total = subtotal - discount + transaction_fee
    return cart_coupon, subtotal, discount, transaction_fee, total
