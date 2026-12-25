
from django import forms

from scently_django.forms import StyledFormMixin

from .models import Review


class ReviewForm(StyledFormMixin, forms.ModelForm):

    class Meta:
        model = Review
        fields = ['rating', 'comment']

        widgets = {
            'comment': forms.Textarea(
                attrs={
                    'placeholder': 'Write your review...',
                    'rows': 4,
                }
            ),
        }

        labels = {
            'rating': 'Your Rating',
            'comment': 'Your Review',
        }