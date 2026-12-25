import logging
from decimal import Decimal

import stripe

from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse

from cart.delivery import get_delivery_fee, get_delivery_progress
from cart.models import Cart, CartItem
from cart.views import _cart_id

from .forms import CheckoutForm
from .models import Order, OrderItem

from django.contrib import messages
from django.utils import timezone
from vouchers.models import Voucher

from django.core.mail import send_mail
from django.template.loader import render_to_string

logger = logging.getLogger(__name__)


@login_required
def checkout(request):

    try:
        cart = Cart.objects.get(cart_id=_cart_id(request))
    except Cart.DoesNotExist:
        return redirect('cart:cart_detail')

    cart_items = CartItem.objects.filter(
        cart=cart,
        active=True
    ).select_related('perfume')

    if not cart_items.exists():
        return redirect('cart:cart_detail')

    subtotal = sum(
        (item.sub_total() for item in cart_items),
        Decimal('0.00')
    )

    discount = Decimal('0.00')
    total = subtotal

    selected_voucher = None
    voucher_id = request.session.get('voucher_id')

    if voucher_id:
        try:
            selected_voucher = Voucher.objects.get(
                id=voucher_id,
                active=True,
                valid_from__lte=timezone.now(),
                valid_to__gte=timezone.now()
            )
        except Voucher.DoesNotExist:
            request.session.pop('voucher_id', None)
            messages.error(
                request,
                'Your previously selected voucher is no longer valid.'
            )

    if selected_voucher:
        discount = (
            subtotal * selected_voucher.discount_amount
            / Decimal('100')
        ).quantize(Decimal('0.01'))

        total = subtotal - discount

    delivery_progress = get_delivery_progress(total)
    delivery_fee = get_delivery_fee(total)
    total += delivery_fee

    if request.method == 'POST':

        if 'apply_voucher' in request.POST:
            voucher_code = request.POST.get('voucher_code', '').strip()

            try:
                selected_voucher = Voucher.objects.get(
                    code__iexact=voucher_code,
                    active=True,
                    valid_from__lte=timezone.now(),
                    valid_to__gte=timezone.now()
                )

                request.session['voucher_id'] = selected_voucher.id

                messages.success(
                    request,
                    f'Voucher {selected_voucher.code} applied successfully.'
                )

            except Voucher.DoesNotExist:
                request.session.pop('voucher_id', None)
                selected_voucher = None

                messages.error(
                    request,
                    'Invalid, expired, or inactive voucher code.'
                )

            return redirect('orders:checkout')

        form = CheckoutForm(request.POST)

        if form.is_valid():
            with transaction.atomic():
                order = Order.objects.create(
                    customer=request.user,
                    first_name=form.cleaned_data['first_name'],
                    last_name=form.cleaned_data['last_name'],
                    email=form.cleaned_data['email'],
                    phone=form.cleaned_data['phone'],
                    billing_address=form.cleaned_data['billing_address'],
                    billing_city=form.cleaned_data['billing_city'],
                    billing_postcode=form.cleaned_data['billing_postcode'],
                    billing_country=form.cleaned_data['billing_country'],
                    shipping_address=form.cleaned_data['shipping_address'],
                    shipping_city=form.cleaned_data['shipping_city'],
                    shipping_postcode=form.cleaned_data['shipping_postcode'],
                    shipping_country=form.cleaned_data['shipping_country'],
                    delivery_fee=delivery_fee,
                    total=total,
                    payment_status='pending'
                )

                for cart_item in cart_items:
                    OrderItem.objects.create(
                        order=order,
                        perfume=cart_item.perfume,
                        perfume_name=cart_item.perfume.name,
                        quantity=cart_item.quantity,
                        price=cart_item.perfume.price
                    )

            stripe.api_key = settings.STRIPE_SECRET_KEY

            line_items = []

            for item in order.items.all():
                line_items.append({
                    'price_data': {
                        'currency': 'eur',
                        'product_data': {
                            'name': item.perfume_name,
                        },
                        'unit_amount': int(item.price * 100),
                    },
                    'quantity': item.quantity,
                })

            stripe_discounts = []

            try:
                if selected_voucher:
                    stripe_coupon = stripe.Coupon.create(
                        percent_off=float(selected_voucher.discount_amount),
                        duration='once'
                    )

                    stripe_discounts.append({
                        'coupon': stripe_coupon.id
                    })

                checkout_session = stripe.checkout.Session.create(
                    allowed_payment_method_types=['card'],
                    line_items=line_items,
                    mode='payment',
                    shipping_options=[{
                        'shipping_rate_data': {
                            'type': 'fixed_amount',
                            'display_name': 'Delivery',
                            'fixed_amount': {
                                'amount': int(delivery_fee * 100),
                                'currency': 'eur',
                            },
                        },
                    }],
                    discounts=stripe_discounts if stripe_discounts else None,
                    success_url=(
                        request.build_absolute_uri(
                            reverse('orders:payment_success')
                        ) + '?session_id={CHECKOUT_SESSION_ID}'
                    ),
                    cancel_url=request.build_absolute_uri(
                        reverse(
                            'orders:payment_cancel',
                            kwargs={'order_number': order.order_number}
                        )
                    ),
                    client_reference_id=str(order.order_number),
                    metadata={
                        'order_number': str(order.order_number),
                    }
                )
            except stripe.StripeError:
                # Nothing was charged, so let the customer try again
                logger.exception('Stripe could not start checkout')
                order.payment_status = 'failed'
                order.save(update_fields=['payment_status'])

                messages.error(
                    request,
                    'We could not start the payment. You have not been charged. '
                    'Please try again.'
                )

                return redirect('orders:checkout')

            order.stripe_session_id = checkout_session.id
            order.save(update_fields=['stripe_session_id'])

            return redirect(checkout_session.url)

    else:
        form = CheckoutForm()

    return render(
        request,
        'orders/checkout.html',
        {
            'form': form,
            'cart_items': cart_items,
            'subtotal': subtotal,
            'total': total,
            'discount': discount,
            'selected_voucher': selected_voucher,
            'delivery_fee': delivery_fee,
            **delivery_progress,
        }
    )

def send_order_confirmation_email(order):
    subject = f'Scently Order Confirmation - {order.order_number}'

    message = render_to_string(
        'orders/emails/order_confirmation_email.txt',
        {'order': order}
    )

    send_mail(
        subject,
        message,
        settings.DEFAULT_FROM_EMAIL,
        [order.email],
        fail_silently=False,
    )

def payment_success(request):
    session_id = request.GET.get('session_id')

    if not session_id:
        return redirect('cart:cart_detail')

    stripe.api_key = settings.STRIPE_SECRET_KEY

    order = get_object_or_404(
        Order,
        stripe_session_id=session_id,
        customer=request.user
    )

    session = stripe.checkout.Session.retrieve(session_id)

    if session.payment_status == 'paid':
        if not order.confirmation_email_sent:
            order.payment_status = 'paid'
            order.save(update_fields=['payment_status'])

            send_order_confirmation_email(order)

            order.confirmation_email_sent = True
            order.save(update_fields=['confirmation_email_sent'])

        try:
            cart = Cart.objects.get(cart_id=_cart_id(request))
            CartItem.objects.filter(
                cart=cart,
                active=True
            ).delete()
        except Cart.DoesNotExist:
            pass

        return redirect(
            'orders:order_confirmation',
            order_number=order.order_number
        )

    return redirect(
        'orders:payment_cancel',
        order_number=order.order_number
    )


@login_required
def payment_cancel(request, order_number):
    order = get_object_or_404(
        Order,
        order_number=order_number,
        customer=request.user
    )

    if order.payment_status == 'pending':
        order.payment_status = 'failed'
        order.save(update_fields=['payment_status'])

    return render(
        request,
        'orders/payment_failed.html',
        {'order': order}
    )


@login_required
def order_confirmation(request, order_number):
    order = get_object_or_404(
        Order,
        order_number=order_number,
        customer=request.user
    )

    return render(
        request,
        'orders/order_confirmation.html',
        {'order': order}
    )


@login_required
def order_history(request):
    orders = Order.objects.filter(
        customer=request.user
    )

    return render(
        request,
        'orders/order_history.html',
        {'orders': orders}
    )


@login_required
def order_details(request, order_number):
    order = get_object_or_404(
        Order.objects.prefetch_related('items'),
        order_number=order_number,
        customer=request.user
    )

    return render(
        request,
        'orders/order_details.html',
        {'order': order}
    )