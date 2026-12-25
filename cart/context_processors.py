from django.conf import settings

from .models import Cart, CartItem

def cart_item_count(request):
    count = 0
    cart_id = request.session.get('cart_id', request.session.session_key)

    if cart_id:
        try:
            cart = Cart.objects.get(
                cart_id=cart_id
            )
            cart_items = CartItem.objects.filter(
                cart=cart,
                active=True
            )
            count = sum(item.quantity for item in cart_items)
        except Cart.DoesNotExist:
            pass
    return {
        'cart_item_count': count,
        'free_delivery_threshold': settings.FREE_DELIVERY_THRESHOLD,
    }
