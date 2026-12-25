
from decimal import Decimal

from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST
from django.utils import timezone

from .delivery import get_delivery_fee, get_delivery_progress
from .models import Cart, CartItem
from perfumes.models import Perfume
from vouchers.models import Voucher


def _cart_id(request):
    if not request.session.session_key:
        request.session.create()

    # Django changes the session key when someone logs in, but keeps the data.
    # Remembering the first key here means they keep their cart.
    if 'cart_id' not in request.session:
        request.session['cart_id'] = request.session.session_key

    return request.session['cart_id']


@require_POST
def add_cart(request, perfume_id):
    perfume = get_object_or_404(Perfume, id=perfume_id)

    cart, created = Cart.objects.get_or_create(
        cart_id=_cart_id(request)
    )

    cart_item, created = CartItem.objects.get_or_create(
        perfume=perfume,
        cart=cart,
        defaults={'quantity': 1}
    )

    if not created:
        cart_item.quantity += 1
        cart_item.save()

    # The Add to Cart button asks for JSON so the page doesn't have to reload
    if request.headers.get('Accept') == 'application/json':
        cart_items = CartItem.objects.filter(cart=cart, active=True)

        return JsonResponse({
            'message': f'{perfume.name} added to cart',
            'cart_item_count': sum(item.quantity for item in cart_items),
        })

    return redirect('cart:cart_detail')


def cart_detail(request):
    cart_items = []
    subtotal = Decimal('0.00')

    try:
        cart = Cart.objects.get(
            cart_id=_cart_id(request)
        )

        cart_items = CartItem.objects.filter(
            cart=cart,
            active=True
        ).select_related('perfume__brand')

        for cart_item in cart_items:
            subtotal += cart_item.sub_total()

    except Cart.DoesNotExist:
        pass

    selected_voucher = None
    discount = Decimal('0.00')
    total = subtotal

    voucher_id = request.session.get('voucher_id')

    if voucher_id:
        try:
            selected_voucher = Voucher.objects.get(
                id=voucher_id,
                active=True,
                valid_from__lte=timezone.now(),
                valid_to__gte=timezone.now()
            )

            discount = (
                subtotal * selected_voucher.discount_amount
                / Decimal('100')
            ).quantize(Decimal('0.01'))

            total = subtotal - discount

        except Voucher.DoesNotExist:
            request.session.pop('voucher_id', None)

    delivery_progress = get_delivery_progress(total)
    delivery_fee = get_delivery_fee(total) if cart_items else Decimal('0.00')
    total += delivery_fee

    return render(
        request,
        'cart/cart.html',
        {
            'cart_items': cart_items,
            'subtotal': subtotal,
            'discount': discount,
            'total': total,
            'selected_voucher': selected_voucher,
            'delivery_fee': delivery_fee,
            **delivery_progress,
        }
    )


@require_POST
def cart_remove(request, perfume_id):
    cart = Cart.objects.get(cart_id=_cart_id(request))
    perfume = get_object_or_404(Perfume, id=perfume_id)

    cart_item = CartItem.objects.get(
        perfume=perfume,
        cart=cart
    )

    if cart_item.quantity > 1:
        cart_item.quantity -= 1
        cart_item.save()
    else:
        cart_item.delete()

    return redirect('cart:cart_detail')


@require_POST
def full_remove(request, perfume_id):
    cart = Cart.objects.get(cart_id=_cart_id(request))
    perfume = get_object_or_404(Perfume, id=perfume_id)

    cart_item = CartItem.objects.get(
        perfume=perfume,
        cart=cart
    )

    cart_item.delete()

    return redirect('cart:cart_detail')
