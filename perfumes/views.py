
from decimal import Decimal, InvalidOperation

from django.core.paginator import Paginator
from django.db.models import Avg, Q, Sum
from django.db.models.functions import Coalesce
from django.shortcuts import get_object_or_404, render
from django.views.generic import DetailView

from .models import Brand, Category, Perfume


def get_active_filters(request, brand_ids, category_ids, minimum, maximum):
    """Build the filter chips. Each link keeps every filter except its own."""
    params = request.GET.copy()
    params.pop('page', None)
    filters = []

    def add_filter(label, name, value):
        remaining = params.copy()
        remaining.setlist(name, [
            item for item in params.getlist(name) if item != str(value)
        ])
        filters.append({'label': label, 'url': f'?{remaining.urlencode()}'})

    for brand in Brand.objects.filter(id__in=brand_ids):
        add_filter(brand.name, 'brand', brand.id)

    for category in Category.objects.filter(id__in=category_ids):
        add_filter(category.name, 'category', category.id)

    if minimum > 0 or maximum < 500:
        remaining = params.copy()
        remaining.pop('min_price', None)
        remaining.pop('max_price', None)
        filters.append({
            'label': f'€{minimum} to €{maximum}',
            'url': f'?{remaining.urlencode()}',
        })

    return filters


def render_catalogue(request, perfumes, category=None):
    query = request.GET.get('q', '').strip()
    brands = [
        int(b) for b in request.GET.getlist('brand') if b.isdigit()
    ]
    categories_selected = [
        int(c) for c in request.GET.getlist('category') if c.isdigit()
    ]

    min_price = request.GET.get('min_price', '0')
    max_price = request.GET.get('max_price', '500')

    if query:
        perfumes = perfumes.filter(
            Q(name__icontains=query)
            | Q(description__icontains=query)
        )

    if brands:
        perfumes = perfumes.filter(brand_id__in=brands)

    if categories_selected:
        perfumes = perfumes.filter(category__id__in=categories_selected)

    try:
        minimum = Decimal(min_price or '0')
        maximum = Decimal(max_price or '500')

        if (
            not minimum.is_finite()
            or not maximum.is_finite()
            or minimum < 0
            or maximum < 0
            or minimum > maximum
        ):
            raise InvalidOperation

    except (InvalidOperation, ValueError):
        min_price = '0'
        max_price = '500'
        minimum = Decimal('0')
        maximum = Decimal('500')

    perfumes = perfumes.filter(
        price__gte=minimum,
        price__lte=maximum
    )

    paginator = Paginator(perfumes.distinct().order_by('id'), 12)
    page_obj = paginator.get_page(request.GET.get('page'))

    page_params = request.GET.copy()
    page_params.pop('page', None)
    page_query = f'{page_params.urlencode()}&' if page_params else ''

    return render(request, 'perfumes/category.html', {
        'perfumes': page_obj,
        'page_obj': page_obj,
        'categories': Category.objects.all(),
        'brands': Brand.objects.all(),
        'category': category,
        'search_query': query,
        'selected_brands': brands,
        'selected_categories': categories_selected,
        'min_price': min_price,
        'max_price': max_price,
        'page_query': page_query,
        'active_filters': get_active_filters(
            request, brands, categories_selected, minimum, maximum
        ),
    })


def get_slides(slides=3, per_slide=3):
    """Groups of perfumes for the homepage slideshow, one from each brand."""
    perfumes = {}

    for perfume in (
        Perfume.objects.select_related('brand')
        .exclude(image='')
        .order_by('-price', 'id')
    ):
        perfumes.setdefault(perfume.brand_id, perfume)

        if len(perfumes) == slides * per_slide:
            break

    perfumes = list(perfumes.values())
    groups = [
        perfumes[start:start + per_slide]
        for start in range(0, len(perfumes), per_slide)
    ]

    # Leave out a half-empty last slide, unless it is the only one
    if len(groups) > 1 and len(groups[-1]) < per_slide:
        groups.pop()

    return groups


def home(request):
    perfumes = Perfume.objects.select_related('brand')

    # Most bought first, then newest. Only paid orders count as sales.
    top_perfumes = list(
        perfumes.annotate(
            sold=Coalesce(
                Sum(
                    'orderitem__quantity',
                    filter=Q(orderitem__order__payment_status='paid')
                ),
                0
            )
        ).order_by('-sold', '-id')[:4]
    )

    return render(request, 'perfumes/home.html', {
        'slides': get_slides(),
        'top_perfumes': top_perfumes,
        'has_sales': bool(top_perfumes) and top_perfumes[0].sold > 0,
        'categories': Category.objects.order_by('id')[:4],
    })


def prod_list(request):
    return render_catalogue(request, Perfume.objects.all())


def products_by_category(request, category_id):
    category = get_object_or_404(Category, id=category_id)

    return render_catalogue(
        request,
        Perfume.objects.filter(category=category),
        category
    )

class PerfumeDetailView(DetailView):
    model = Perfume
    template_name = 'perfumes/product.html'
    context_object_name = 'perfume'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        context['reviews'] = self.object.reviews.select_related(
            'user'
        ).all()

        context['average_rating'] = self.object.reviews.aggregate(
            average=Avg('rating')
        )['average']

        context['has_reviewed'] = (
            self.request.user.is_authenticated
            and self.object.reviews.filter(user=self.request.user).exists()
        )

        return context