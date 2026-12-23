from django import forms
from django.contrib import admin, messages
from django.core.exceptions import PermissionDenied
from django.shortcuts import redirect, render
from django.urls import path, reverse

from .importer import (
    OPTIONAL_COLUMNS, REQUIRED_COLUMNS, ImportFailed, import_perfumes,
)
from .models import Brand, Category, Perfume

# Register your models here.
admin.site.register(Brand)
admin.site.register(Category)


class PerfumeImportForm(forms.Form):
    csv_file = forms.FileField(label='CSV file')


@admin.register(Perfume)
class PerfumeAdmin(admin.ModelAdmin):
    list_display = ('name', 'brand', 'size_ml', 'price', 'rrp')
    list_filter = ('category', 'brand')
    search_fields = ('name', 'brand__name')
    list_select_related = ('brand',)

    def get_urls(self):
        return [
            path(
                'import/',
                self.admin_site.admin_view(self.import_view),
                name='perfumes_perfume_import',
            ),
        ] + super().get_urls()

    def has_import_permission(self, request):
        # An import can also create the brands and categories it mentions
        return request.user.has_perms([
            'perfumes.add_perfume',
            'perfumes.change_perfume',
            'perfumes.add_brand',
            'perfumes.add_category',
        ])

    def changelist_view(self, request, extra_context=None):
        return super().changelist_view(request, {
            **(extra_context or {}),
            'has_import_permission': self.has_import_permission(request),
        })

    def import_view(self, request):
        if not self.has_import_permission(request):
            raise PermissionDenied

        form = PerfumeImportForm(request.POST or None, request.FILES or None)
        import_errors = []

        if request.method == 'POST' and form.is_valid():
            try:
                created, updated = import_perfumes(
                    form.cleaned_data['csv_file'].read()
                )
            except ImportFailed as error:
                import_errors = error.errors
            else:
                messages.success(
                    request,
                    f'Import finished: {created} added, {updated} updated.'
                )
                return redirect(reverse('admin:perfumes_perfume_changelist'))

        return render(request, 'admin/perfumes/perfume/import.html', {
            **self.admin_site.each_context(request),
            'title': 'Import perfumes',
            'opts': self.model._meta,
            'form': form,
            'import_errors': import_errors,
            'required_columns': REQUIRED_COLUMNS,
            'optional_columns': OPTIONAL_COLUMNS,
        })
