
from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator


class Voucher(models.Model):
    code = models.CharField(
        max_length=50,
        unique=True
    )

    valid_from = models.DateTimeField()

    valid_to = models.DateTimeField()

    discount_amount = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        validators=[
            MinValueValidator(0.01),
            MaxValueValidator(100.00)
        ],
        help_text="Discount percentage (e.g. 10.00 for 10%)"
    )

    active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return self.code
