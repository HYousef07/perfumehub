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
        

class ReviewDisplayAndModelTests(ReviewTests):

    def test_review_appears_on_perfume_detail_page(self):
        response = self.client.get(
            self.perfume.get_absolute_url()
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn(self.review, response.context['reviews'])

    def test_review_displays_username_and_comment(self):
        response = self.client.get(
            self.perfume.get_absolute_url()
        )

        self.assertContains(response, 'reviewuser')
        self.assertContains(response, 'Excellent perfume!')

    def test_review_is_linked_to_correct_perfume(self):
        self.assertEqual(self.review.perfume, self.perfume)

    def test_review_is_linked_to_correct_user(self):
        self.assertEqual(self.review.user, self.user)

    def test_review_string_representation(self):
        self.assertEqual(
            str(self.review),
            'reviewuser - Review Perfume'
        )

    def test_review_creation_timestamp_is_set(self):
        self.assertIsNotNone(self.review.created_at)

    def test_review_update_timestamp_changes(self):
        original_updated_at = self.review.updated_at

        self.review.comment = 'Updated review comment'
        self.review.save()

        self.review.refresh_from_db()

        self.assertGreaterEqual(
            self.review.updated_at,
            original_updated_at
        )

    def test_reviews_are_ordered_newest_first(self):
        older_review = self.review

        newer_review = Review.objects.create(
            user=self.other_user,
            perfume=self.perfume,
            rating=4,
            comment='Newer review'
        )

        reviews = list(
            self.perfume.reviews.all()
        )

        self.assertEqual(reviews[0], newer_review)
        self.assertEqual(reviews[1], older_review)

    def test_different_users_can_review_same_perfume(self):
        second_review = Review.objects.create(
            user=self.other_user,
            perfume=self.perfume,
            rating=4,
            comment='Another customer review'
        )

        self.assertEqual(
            Review.objects.filter(
                perfume=self.perfume
            ).count(),
            2
        )

        self.assertEqual(second_review.user, self.other_user)

    def test_review_comment_can_contain_long_text(self):
        long_comment = 'Excellent perfume! ' * 100

        self.review.comment = long_comment
        self.review.save()

        self.review.refresh_from_db()

        self.assertEqual(self.review.comment, long_comment)
