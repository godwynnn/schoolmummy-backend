from django.db import models
from django.utils import timezone

from apps.authentication.models import User
from apps.pay.models import Invoice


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
    invoice = models.ForeignKey(Invoice, on_delete=models.CASCADE, null=True, blank=True)  # link to invoice
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    paid = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.amount} NGN for {self.referral.referred_user.email}"


class Payout(models.Model):
    partner = models.ForeignKey(Partner, on_delete=models.CASCADE, related_name="payouts")
    commissions = models.ManyToManyField('Commission', related_name='payouts')  # link to commissions
    total_amount = models.DecimalField(max_digits=10, decimal_places=2)
    paid_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Payout of {self.total_amount} NGN to {self.partner.user.email}"
