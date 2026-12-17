from django.core.management.base import BaseCommand
from django.contrib.auth.models import Group, Permission
from django.contrib.contenttypes.models import ContentType

from perfumes.models import Perfume, Brand, Category
from orders.models import Order, OrderItem
from vouchers.models import Voucher


class Command(BaseCommand):
    help = 'Configure permissions for Customer and Manager groups'

    def handle(self, *args, **kwargs):
        customer_group, _ = Group.objects.get_or_create(name='Customer')
        manager_group, _ = Group.objects.get_or_create(name='Manager')

        models = [
            Perfume,
            Brand,
            Category,
            Order,
            OrderItem,
            Voucher,
        ]

        permissions = Permission.objects.filter(
            content_type__in=[
                ContentType.objects.get_for_model(model)
                for model in models
            ],
            codename__in=[
                f'{action}_{model._meta.model_name}'
                for model in models
                for action in ['add', 'change', 'delete', 'view']
            ]
        )

        manager_group.permissions.add(*permissions)

        self.stdout.write(
            self.style.SUCCESS(
                'Manager permissions configured successfully.'
            )
        )