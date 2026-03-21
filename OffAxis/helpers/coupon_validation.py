from ..models import CartCoupon
from django.utils import timezone


def validate_cart_coupon(cart):
    cart_coupon = (
        CartCoupon.objects
        .filter(cart=cart)
        .select_related("coupon")
        .first()
    )

    if not cart_coupon:
        return None

    coupon = cart_coupon.coupon

    if (
        not coupon.is_active
        or (coupon.expires_at and coupon.expires_at < timezone.now())
    ):
        coupon.is_active = False
        coupon.save()
        cart_coupon.delete()
        return None

    return cart_coupon
