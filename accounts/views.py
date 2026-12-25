from django.views.generic.edit import CreateView, UpdateView
from django.views.generic import DetailView
from django.contrib.auth import login
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.models import Group
from django.urls import reverse_lazy, reverse

from .forms import CustomUserCreationForm, ProfileForm
from .models import CustomUser, Profile


def create_user_groups():
    Group.objects.get_or_create(name='Customer')
    Group.objects.get_or_create(name='Manager')


class SignUpView(CreateView):
    model = CustomUser
    form_class = CustomUserCreationForm
    template_name = 'registration/signup.html'
    success_url = reverse_lazy('perfumes:all_products')

    def form_valid(self, form):
        response = super().form_valid(form)

        create_user_groups()
        customer_group = Group.objects.get(name='Customer')
        self.object.groups.add(customer_group)

        login(self.request, self.object)
        return response


class ProfileEditView(LoginRequiredMixin, UpdateView):
    model = Profile
    form_class = ProfileForm
    template_name = 'registration/edit_profile.html'

    def get_queryset(self):
        # People can only edit their own profile
        return Profile.objects.filter(user=self.request.user)

    def get_success_url(self):
        return reverse('accounts:show_profile', kwargs={'pk': self.object.pk})


class ProfilePageView(LoginRequiredMixin, DetailView):
    model = Profile
    template_name = 'registration/user_profile.html'