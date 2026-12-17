from django.test import TestCase
from django.contrib.auth import get_user_model
from django.urls import reverse
from decimal import Decimal

from perfumes.models import Perfume, Brand, Category
from reviews.models import Review


class ReviewTests(TestCase):

    def setUp(self):
        User = get_user_model()

        self.user = User.objects.create_user(
            username='reviewuser',
            email='review@test.com',
            password='testpassword123'
        )

        self.other_user = User.objects.create_user(
            username='otherreviewuser',
            email='other@test.com',
            password='testpassword123'
        )

        self.staff_user = User.objects.create_user(
            username='staffuser',
            email='staff@test.com',
            password='testpassword123',
            is_staff=True
        )

        self.brand = Brand.objects.create(
            name='Review Brand'
        )

        self.category = Category.objects.create(
            name='Review Category'
        )

        self.perfume = Perfume.objects.create(
            name='Review Perfume',
            brand=self.brand,
            description='Perfume for review testing',
            price=Decimal('50.00'),
            size_ml=100
        )

        self.perfume.category.add(self.category)

        self.review = Review.objects.create(
            user=self.user,
            perfume=self.perfume,
            rating=5,
            comment='Excellent perfume!'
        )

    def test_submit_review_requires_login(self):
        response = self.client.get(
            reverse(
                'reviews:submit_review',
                kwargs={'perfume_id': self.perfume.id}
            )
        )

        self.assertEqual(response.status_code, 302)

    def test_submit_review_page_displays_form(self):
        self.client.force_login(self.other_user)

        response = self.client.get(
            reverse(
                'reviews:submit_review',
                kwargs={'perfume_id': self.perfume.id}
            )
        )

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(
            response,
            'reviews/submit_review.html'
        )

    def test_user_can_submit_review(self):
        self.client.force_login(self.other_user)

        response = self.client.post(
            reverse(
                'reviews:submit_review',
                kwargs={'perfume_id': self.perfume.id}
            ),
            {
                'rating': 4,
                'comment': 'Very nice perfume!'
            }
        )

        self.assertRedirects(
            response,
            self.perfume.get_absolute_url()
        )

        self.assertTrue(
            Review.objects.filter(
                user=self.other_user,
                perfume=self.perfume,
                rating=4
            ).exists()
        )

    def test_user_cannot_review_same_perfume_twice(self):
        self.client.force_login(self.user)

        response = self.client.post(
            reverse(
                'reviews:submit_review',
                kwargs={'perfume_id': self.perfume.id}
            ),
            {
                'rating': 3,
                'comment': 'Second review'
            }
        )

        self.assertEqual(
            Review.objects.filter(
                user=self.user,
                perfume=self.perfume
            ).count(),
            1
        )

    def test_review_rating_must_be_valid(self):
        self.client.force_login(self.other_user)

        response = self.client.post(
            reverse(
                'reviews:submit_review',
                kwargs={'perfume_id': self.perfume.id}
            ),
            {
                'rating': 6,
                'comment': 'Invalid rating'
            }
        )

        self.assertEqual(response.status_code, 200)

        self.assertFalse(
            Review.objects.filter(
                user=self.other_user,
                perfume=self.perfume
            ).exists()
        )

    def test_user_can_edit_own_review(self):
        self.client.force_login(self.user)

        response = self.client.post(
            reverse(
                'reviews:edit_review',
                kwargs={'review_id': self.review.id}
            ),
            {
                'rating': 4,
                'comment': 'Updated review'
            }
        )

        self.review.refresh_from_db()

        self.assertRedirects(
            response,
            self.perfume.get_absolute_url()
        )

        self.assertEqual(self.review.rating, 4)
        self.assertEqual(
            self.review.comment,
            'Updated review'
        )

    def test_user_cannot_edit_another_users_review(self):
        self.client.force_login(self.other_user)

        response = self.client.post(
            reverse(
                'reviews:edit_review',
                kwargs={'review_id': self.review.id}
            ),
            {
                'rating': 1,
                'comment': 'Unauthorized edit'
            }
        )

        self.review.refresh_from_db()

        self.assertRedirects(
            response,
            self.perfume.get_absolute_url()
        )

        self.assertEqual(self.review.rating, 5)

    def test_staff_can_edit_another_users_review(self):
        self.client.force_login(self.staff_user)

        response = self.client.post(
            reverse(
                'reviews:edit_review',
                kwargs={'review_id': self.review.id}
            ),
            {
                'rating': 3,
                'comment': 'Staff updated review'
            }
        )

        self.review.refresh_from_db()

        self.assertRedirects(
            response,
            self.perfume.get_absolute_url()
        )

        self.assertEqual(self.review.rating, 3)

    def test_user_can_delete_own_review(self):
        self.client.force_login(self.user)

        response = self.client.post(
            reverse(
                'reviews:delete_review',
                kwargs={'review_id': self.review.id}
            )
        )

        self.assertRedirects(
            response,
            self.perfume.get_absolute_url()
        )

        self.assertFalse(
            Review.objects.filter(
                id=self.review.id
            ).exists()
        )

    def test_user_cannot_delete_another_users_review(self):
        self.client.force_login(self.other_user)

        response = self.client.post(
            reverse(
                'reviews:delete_review',
                kwargs={'review_id': self.review.id}
            )
        )

        self.assertRedirects(
            response,
            self.perfume.get_absolute_url()
        )

        self.assertTrue(
            Review.objects.filter(
                id=self.review.id
            ).exists()
        )

    def test_delete_review_requires_post(self):
        self.client.force_login(self.user)

        response = self.client.get(
            reverse(
                'reviews:delete_review',
                kwargs={'review_id': self.review.id}
            )
        )

        self.assertEqual(response.status_code, 405)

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