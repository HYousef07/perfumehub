from django.urls import path

from . import views

app_name = 'wishlist'

urlpatterns = [
    path('', views.wishlist, name='wishlist'),
    path('toggle/<int:perfume_id>/', views.toggle_wishlist, name='toggle'),
]
