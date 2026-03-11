from django.db import models

from apps.authentication.models import User
from apps.utils.uuid_generator import generate_custom_id, generate_random_numbers
# Create your models here.


class AccountDetail(models.Model):
    """
    Bank account details for any user.
    Used for payouts, refunds, and future transfers.
    """

    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name="account_detail"
    )
    id = models.CharField(
        primary_key=True,
        max_length=50,
        default=generate_custom_id,
        editable=False,
    )

    account_name = models.CharField(max_length=255)
    account_number = models.CharField(max_length=20)
    bank_code = models.CharField(max_length=10)
    bank_name = models.CharField(max_length=100)
    recipient_code = models.CharField(default='',blank=True,max_length=200)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Account Detail"
        verbose_name_plural = "Account Details"

    def __str__(self):
        return f"{self.user} – {self.bank_name}"