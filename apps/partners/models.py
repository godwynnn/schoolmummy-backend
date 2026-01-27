from django.db import models
from django.utils import timezone

from apps.authentication.models import User
from apps.pay.models import Invoice, Transfers
from apps.utils.uuid_generator import generate_random_numbers
from django.core.exceptions import ObjectDoesNotExist


class Partner(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    active = models.BooleanField(default=True)
    joined_at = models.DateTimeField(auto_now_add=True)
    def __str__(self):
        return f"{self.user.email} Partner"

class Referral(models.Model):
    partner = models.ForeignKey(Partner, on_delete=models.CASCADE, related_name="referrals")
    referred_user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="referred_by")
    active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def is_active(self):
        return self.active and timezone.now().date() <= self.subscription_end

    def __str__(self):
        return f"Referral: {self.referred_user.email} by {self.partner.user.email}"

class Commission(models.Model):
    referral = models.ForeignKey(Referral, on_delete=models.CASCADE, related_name="commissions")
    invoice = models.ForeignKey(Invoice, on_delete=models.CASCADE, null=True, blank=True,related_name="commissions")  # link to invoice
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    migrated = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["referral", "invoice"],
                name="unique_commission_per_referral_invoice",
            )
        ]

    def __str__(self):
        return f"{self.amount} NGN for {self.referral.referred_user.email}"


class Payout(models.Model):
    partner = models.ForeignKey(
        Partner,
        on_delete=models.CASCADE,
        related_name="payouts"
    )
    transfer = models.OneToOneField(
        Transfers,
        null=True, default=None,blank=True,
        on_delete=models.CASCADE,
        related_name="payout"
    )

    total_amount = models.DecimalField(max_digits=12, decimal_places=2)

    paid = models.BooleanField(default=False)
    paid_at = models.DateTimeField(null=True, blank=True)

    reference = models.CharField(max_length=100,default='', unique=True)
    transfer_code = models.CharField(max_length=100, null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    commissions = models.ManyToManyField("Commission", related_name="payouts")

    def __str__(self):
        return f"Payout {self.reference} - {self.partner.user.email}"


    def save(self, *args, **kwargs):
        if not self.reference:
            for _ in range(5):
                reference = generate_random_numbers(10)
                try:
                    Invoice.objects.get(reference = reference)
                except ObjectDoesNotExist:
                    self.reference = reference
                    break
        super().save(*args, **kwargs)


class PayoutAttempt(models.Model):
    payout = models.ForeignKey(
        Payout,
        on_delete=models.CASCADE,
        related_name="attempts"
    )

    attempt_number = models.PositiveIntegerField()
    status = models.CharField(
        max_length=20,
        choices=[
            ("pending", "Pending"),
            ("success", "Success"),
            ("failed", "Failed"),
        ]
    )

    response_payload = models.JSONField(null=True, blank=True)
    error_message = models.TextField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("payout", "attempt_number")
