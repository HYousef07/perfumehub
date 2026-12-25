from django.utils.functional import SimpleLazyObject

from .models import WishlistItem


def wishlist_ids(request):
    """The perfumes the signed-in user has saved, so their hearts show as full."""
    def get_ids():
        if not request.user.is_authenticated:
            return set()

        return set(
            WishlistItem.objects.filter(user=request.user)
            .values_list('perfume_id', flat=True)
        )

    # Lazy, so pages without hearts don't run the query
    return {'wishlist_ids': SimpleLazyObject(get_ids)}
