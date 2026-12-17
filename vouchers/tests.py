from decimal import Decimal
from datetime import timedelta

from django.test import TestCase
from django.utils import timezone
from django.core.exceptions import ValidationError

from vouchers.models import Voucher


class VoucherModelTests(TestCase):

    def setUp(self):
        self.voucher = Voucher.objects.create(
            code='SAVE10',
            valid_from=timezone.now() - timedelta(days=1),
            valid_to=timezone.now() + timedelta(days=1),
            discount_amount=Decimal('10.00'),
            active=True
        )

    def test_voucher_creation(self):
        self.assertEqual(self.voucher.code, 'SAVE10')
        self.assertEqual(
            self.voucher.discount_amount,
            Decimal('10.00')
        )
        self.assertTrue(self.voucher.active)

    def test_voucher_string_representation(self):
        self.assertEqual(str(self.voucher), 'SAVE10')

    def test_voucher_code_must_be_unique(self):
        with self.assertRaises(Exception):
            Voucher.objects.create(
                code='SAVE10',
                valid_from=timezone.now(),
                valid_to=timezone.now() + timedelta(days=1),
                discount_amount=Decimal('15.00'),
                active=True
            )

    def test_discount_must_be_at_least_point_zero_one(self):
        voucher = Voucher(
            code='INVALID01',
            valid_from=timezone.now(),
            valid_to=timezone.now() + timedelta(days=1),
            discount_amount=Decimal('0.00'),
            active=True
        )

        with self.assertRaises(ValidationError):
            voucher.full_clean()

    def test_discount_cannot_exceed_one_hundred(self):
        voucher = Voucher(
            code='INVALID100',
            valid_from=timezone.now(),
            valid_to=timezone.now() + timedelta(days=1),
            discount_amount=Decimal('100.01'),
            active=True
        )

        with self.assertRaises(ValidationError):
            voucher.full_clean()

    def test_voucher_can_be_inactive(self):
        self.voucher.active = False
        self.voucher.save()

        self.voucher.refresh_from_db()

        self.assertFalse(self.voucher.active)

    def test_expired_voucher_date(self):
        self.voucher.valid_to = timezone.now() - timedelta(days=1)
        self.voucher.save()

        self.assertLess(self.voucher.valid_to, timezone.now())

    def test_future_voucher_date(self):
        self.voucher.valid_from = timezone.now() + timedelta(days=1)
        self.voucher.save()

        self.assertGreater(self.voucher.valid_from, timezone.now())

    def test_voucher_discount_of_one_hundred_is_valid(self):
        voucher = Voucher(
            code='FULL100',
            valid_from=timezone.now(),
            valid_to=timezone.now() + timedelta(days=1),
            discount_amount=Decimal('100.00'),
            active=True
        )

        voucher.full_clean()

        self.assertEqual(
            voucher.discount_amount,
            Decimal('100.00')
        )