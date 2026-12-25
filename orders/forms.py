
from django import forms

from scently_django.forms import StyledFormMixin


class CheckoutForm(StyledFormMixin, forms.Form):
    first_name = forms.CharField(max_length=100)
    last_name = forms.CharField(max_length=100)
    email = forms.EmailField()
    phone = forms.CharField(max_length=20)

    billing_address = forms.CharField(max_length=250)
    billing_city = forms.CharField(max_length=100)
    billing_postcode = forms.CharField(max_length=20)
    billing_country = forms.CharField(max_length=100)

    shipping_address = forms.CharField(max_length=250)
    shipping_city = forms.CharField(max_length=100)
    shipping_postcode = forms.CharField(max_length=20)
    shipping_country = forms.CharField(max_length=100)

    # Lets the browser fill in saved addresses
    autocomplete = {
        'first_name': 'given-name',
        'last_name': 'family-name',
        'email': 'email',
        'phone': 'tel',
        'billing_address': 'billing street-address',
        'billing_city': 'billing address-level2',
        'billing_postcode': 'billing postal-code',
        'billing_country': 'billing country-name',
        'shipping_address': 'shipping street-address',
        'shipping_city': 'shipping address-level2',
        'shipping_postcode': 'shipping postal-code',
        'shipping_country': 'shipping country-name',
    }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        for name, value in self.autocomplete.items():
            self.fields[name].widget.attrs['autocomplete'] = value
