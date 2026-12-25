from decimal import Decimal

from django.conf import settings


def get_delivery_fee(total):
    """Return the delivery cost for an order total, after any voucher."""
    if total >= Decimal(settings.FREE_DELIVERY_THRESHOLD):
        return Decimal('0.00')

    return Decimal(settings.DELIVERY_FEE)


def get_delivery_progress(total):
    """Return how close an order total is to free delivery."""
    threshold = Decimal(settings.FREE_DELIVERY_THRESHOLD)
    remaining = max(Decimal('0.00'), threshold - total)

    if remaining:
        percent = int(total / threshold * 100)
    else:
        percent = 100

    return {
        'free_delivery_remaining': remaining,
        'free_delivery_percent': percent,
    }
