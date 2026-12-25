from django import template

from perfumes.models import Category

register = template.Library()


@register.simple_tag
def get_categories():
    """Return every category, for the menus and the footer."""
    return Category.objects.order_by('name')
