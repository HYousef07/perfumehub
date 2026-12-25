from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm

from scently_django.forms import StyledFormMixin

from .models import CustomUser, Profile


class CustomUserCreationForm(StyledFormMixin, UserCreationForm):

    class Meta:
        model = CustomUser
        fields = ('username','email','age','phone_number','password1','password2')


class LoginForm(StyledFormMixin, AuthenticationForm):
    pass


class ProfileForm(StyledFormMixin, forms.ModelForm):

    class Meta:
        model = Profile
        fields = ['date_of_birth', 'fav_perfume']

        widgets = {
            'date_of_birth': forms.DateInput(
                attrs={'type': 'date'},
                format='%Y-%m-%d'
            ),
        }

        labels = {
            'fav_perfume': 'Favourite perfume',
        }
