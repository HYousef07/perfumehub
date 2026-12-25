from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import redirect_to_login
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from perfumes.models import Perfume

from .models import WishlistItem


@login_required
def wishlist(request):
    items = request.user.wishlist_items.select_related('perfume__brand')

    return render(request, 'wishlist/wishlist.html', {
        'perfumes': [item.perfume for item in items],
    })


@require_POST
def toggle_wishlist(request, perfume_id):
    perfume = get_object_or_404(Perfume, id=perfume_id)

    if not request.user.is_authenticated:
        return redirect_to_login(perfume.get_absolute_url())

    item, saved = WishlistItem.objects.get_or_create(
        user=request.user,
        perfume=perfume
    )

    if not saved:
        item.delete()

    # The heart asks for JSON so the page doesn't have to reload
    if request.headers.get('Accept') == 'application/json':
        return JsonResponse({'saved': saved})

    next_url = request.POST.get('next', '')

    if not url_has_allowed_host_and_scheme(
        next_url,
        allowed_hosts={request.get_host()},
        require_https=request.is_secure()
    ):
        next_url = perfume.get_absolute_url()

    return redirect(next_url)
