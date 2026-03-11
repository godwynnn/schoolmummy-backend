from django.db import models
from apps.authentication.models import User
from datetime import datetime
from django.core.exceptions import ObjectDoesNotExist
# from users import models as cmodels
from django.utils.crypto import get_random_string
from apps.utils.uuid_generator import generate_custom_id, generate_random_numbers
from django.utils import timezone
from django.db.models.signals import post_save, post_delete
from django.dispatch import receiver


class Wallets(models.Model):   
    id = models.CharField(
        primary_key=True,
        max_length=50,
        default=generate_custom_id,
        editable=False,
    )

    user = models.OneToOneField(User,on_delete=models.CASCADE,null=True,blank=True)
    balance = models.IntegerField(default=0,blank=True)
    date_time_added = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return self.user.get_full_name()

    class Meta:
        
        db_table = 'wallets'


    # def save(self,*args,**kwargs):
  
    #     super(Wallet,self).save()


class Currency(models.Model):
    
    id = models.CharField(
        primary_key=True,
        max_length=50,
        default=generate_custom_id,
        editable=False,
    )
    name = models.CharField(default='',max_length=10,blank=True)
    symbol = models.CharField(default='',max_length=10,blank=True)

    def __str__(self) -> str:
        return self.name



class Banks(models.Model):
    user=models.ForeignKey(User,on_delete=models.CASCADE,null=True,blank=True)
    id = models.CharField(
        primary_key=True,
        max_length=50,
        default=generate_custom_id,
        editable=False,
    )
    name = models.CharField(default='',max_length=200,blank=True)
    code = models.CharField(default='',max_length=200,blank=True)
    account_number=models.CharField(default='',max_length=200,blank=True)
    # recepient_code=models.CharField(default='',max_length=200,blank=True)
    logo = models.FileField(upload_to='banks/logos/', max_length=10,blank=True)

    def __str__(self) -> str:
        return self.name


    class Meta:
        
        db_table = 'banks'


PROCESSORS = (
    ('paystack', 'Paystack'),
    ('stripe', 'Stripe'),
    ('paypal', 'PayPal'),
    ('manual', 'Manual'),
)

PAYMENT_TYPES = (
    ('cheque', 'Cheque'),
    ('bank_transfer', 'Bank Transfer'),
    ('online', 'Online'),
    ('pos', 'P.O.S'),
)

PAYMENT_STATUS = (
    ('pending', 'Pending'),
    ('success', 'Success'),
    ('failed', 'Failed'),
    ('expired', 'Expired'),
)


def generate_unique_reference():
    """Generate a truly unique reference for online payment."""
    while True:
        reference = get_random_string(16).upper()
        if not Payment.objects.filter(reference=reference).exists():
            return reference


class PaymentAttempt(models.Model):
    """
    Represents each attempt to pay for a invoice or any service.
    """
    id = models.CharField(primary_key=True, max_length=50, default=generate_custom_id, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, null=True, blank=True)
    amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    reference = models.CharField(max_length=100, unique=True, blank=True)
    processor = models.CharField(max_length=20, choices=PROCESSORS, blank=True, default='')
    processor_payment_id = models.CharField(max_length=200, blank=True, default='')
    currency = models.CharField(max_length=10, default='NGN', blank=True)
    status = models.CharField(max_length=50, choices=PAYMENT_STATUS, default='pending')
    is_successful = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def save(self, *args, **kwargs):
        # Generate unique reference if not set
        if not self.reference:
            while True:
                ref = get_random_string(50)
                if not PaymentAttempt.objects.filter(reference=ref).exists():
                    self.reference = ref
                    break
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.reference} - {self.processor} - {self.status}"


class Payment(models.Model):
    id = models.CharField(primary_key=True, max_length=50, default=generate_custom_id, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, null=True, blank=True)
    amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    name = models.CharField(max_length=100, null=True, blank=True)
    reference = models.CharField(max_length=100, unique=True, blank=True)
    processor = models.CharField(max_length=20, choices=PROCESSORS, blank=True, default='')
    processor_payment_id = models.CharField(max_length=200, blank=True, default='')  # Processor’s internal ID
    currency = models.CharField(max_length=10, default='NGN', blank=True)
    status = models.CharField(max_length=50, choices=PAYMENT_STATUS, default='pending')
    is_paid = models.BooleanField(default=False)
    approved = models.BooleanField(default=False)
    is_deleted = models.BooleanField(default=False)
    date_time_added = models.DateTimeField(auto_now_add=True)
    date_time_paid = models.DateTimeField(null=True, blank=True)
    date_time_approved = models.DateTimeField(null=True, blank=True)

    def save(self, *args, **kwargs):
        # Auto-generate unique reference if not set
        if not self.reference:
            exist = True
            while exist:
                ref = get_random_string(50)
                if not Payment.objects.filter(reference=ref).exists():
                    self.reference = ref
                    exist = False
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.reference} - {self.amount}"

    class Meta:
        db_table = 'payments'
        ordering = ['-date_time_added']

    def __str__(self):
        return f"{self.reference} - {self.amount} ({self.processor or 'N/A'})"

    def save(self, *args, **kwargs):
        # Auto-generate amount for known plans
        if self.name:
            plan = self.name.lower().strip()
            if plan == 'basic':
                self.amount = 4000
            elif plan == 'standard':
                self.amount = 7000

        # Generate unique reference if missing
        if not self.reference:
            self.reference = generate_unique_reference()

        # Auto-mark paid if status is success
        if self.status == 'success' and not self.is_paid:
            self.is_paid = True
            self.date_time_paid = datetime.now()

        super().save(*args, **kwargs)

    def mark_as_paid(self, processor_id=None):
        """Convenience method for confirming successful payment."""
        self.status = 'success'
        self.is_paid = True
        self.date_time_paid = datetime.now()
        if processor_id:
            self.processor_payment_id = processor_id
        self.save(update_fields=['status', 'is_paid', 'date_time_paid', 'processor_payment_id'])

    def soft_delete(self, reason=''):
        """Soft delete the payment record instead of removing it."""
        self.is_deleted = True
        self.delete_reason = reason
        self.save(update_fields=['is_deleted', 'delete_reason'])




class Invoice(models.Model):
    id = models.CharField(primary_key=True, max_length=50, default=generate_custom_id, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    reference = models.CharField(max_length=50, default=generate_random_numbers, editable=False)
    payment = models.ForeignKey(Payment, null=True, blank=True, on_delete=models.CASCADE)
    payment_attempts = models.ManyToManyField(PaymentAttempt, blank=True, related_name="invoices")
    billing_month = models.DateField(default=None, null = True)
    amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)

    start_date = models.DateField(null=True)
    expiry_date = models.DateField(null=True)

    is_active = models.BooleanField(default=False)
    is_expired = models.BooleanField(default=False)
    is_deleted = models.BooleanField(default=False)
    is_used = models.BooleanField(default=False)

    purpose = models.CharField(max_length=200, default="Invoice")
    expire_notification_sent = models.BooleanField(default=False)
    is_reminder_sent = models.BooleanField(default=False)

    date_time_added = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = "invoices"
        unique_together = ("user", "billing_month")

    def recalculate_amount(self):
        total = self.items.aggregate(
            total=models.Sum("amount")
        )["total"] or 0
        self.amount = total
        self.save(update_fields=["amount"])

    def mark_items_paid(self):
        self.items.filter(is_paid=False).update(is_paid=True)

    def save(self, *args, **kwargs):
        if self.expiry_date:
            today = timezone.now().date()
            self.is_expired = self.expiry_date < today
            self.is_active = not self.is_expired
            self.is_used = self.is_expired
        if not self.reference:
            for _ in range(5):
                reference = f'SMI_{generate_random_numbers(10)}'
                try:
                    Invoice.objects.get(reference = reference)
                except ObjectDoesNotExist:
                    self.reference = reference
                    break
        super().save(*args, **kwargs)


class InvoiceItem(models.Model):
    ITEM_TYPE_CHOICES = (
        ("subscription", "Subscription"),
        ("verification", "Verification"),
        ("addon", "Addon"),
        ("penalty", "Penalty"),
        ("adjustment", "Adjustment"),
    )

    BILLING_SUBJECT_CHOICES = (
        ("school", "School"),
        ("campus", "Campus"),
        ("user", "User"),
        ("system", "System"),
    )

    id = models.CharField(
        primary_key=True,
        max_length=50,
        default=generate_custom_id,
        editable=False,
    )

    invoice = models.ForeignKey(
        "Invoice",
        null=True,
        blank=True,
        related_name="items",
        on_delete=models.CASCADE,
    )

    user = models.ForeignKey(User, on_delete=models.CASCADE)

    # -------------------------------
    # BILLING CLASSIFICATION
    # -------------------------------
    item_type = models.CharField(
        max_length=30,
        choices=ITEM_TYPE_CHOICES,
    )

    billing_subject_type = models.CharField(
        max_length=20,
        default='',
        choices=BILLING_SUBJECT_CHOICES,
        help_text="What entity this item bills (school, campus, etc.)",
    )

    billing_subject_id = models.CharField(
        max_length=100,
        default='',
        help_text="ID of the billed entity",
    )

    # Optional external reference (plan ID, verification ID, etc.)
    reference_id = models.CharField(
        max_length=100,
        null=True,
        blank=True,
        help_text="Optional external reference (plan, verification, etc.)",
    )

    # -------------------------------
    # FINANCIALS
    # -------------------------------
    description = models.CharField(max_length=255)
    amount = models.DecimalField(max_digits=12, decimal_places=2)

    # -------------------------------
    # PAYMENT STATE
    # -------------------------------
    is_paid = models.BooleanField(default=False)
    is_migrated = models.BooleanField(default=False)

    due_date = models.DateField(null=True, blank=True)

    # Billing period (CRITICAL)
    start_date = models.DateField(null=True)
    expiry_date = models.DateField(null=True)

    # -------------------------------
    # LIFECYCLE FLAGS
    # -------------------------------
    is_active = models.BooleanField(default=False)
    is_expired = models.BooleanField(default=False)
    is_used = models.BooleanField(default=False)

    purpose = models.CharField(
        max_length=200,
        default="Invoice item",
    )

    expire_notification_sent = models.BooleanField(default=False)
    is_reminder_sent = models.BooleanField(default=False)

    date_time_added = models.DateTimeField(auto_now_add=True)
    billing_month = models.DateField(default=None, null = True)
    class Meta:
        db_table = "invoice_items"

        indexes = [
            models.Index(fields=["user", "is_paid"]),
            models.Index(fields=["invoice"]),
            models.Index(fields=["billing_subject_type", "billing_subject_id"]),
            models.Index(fields=["start_date", "expiry_date"]),
        ]

        constraints = [
            models.UniqueConstraint(
                fields=[
                    "user",
                    "item_type",
                    "billing_subject_type",
                    "billing_subject_id",
                    "billing_month",
                ],
                name="unique_invoice_item_per_billing_month",
            )
        ]

    def __str__(self):
        return f"{self.description} ({self.amount})"

@receiver([post_save, post_delete], sender=InvoiceItem)
def update_invoice_total(sender, instance, **kwargs):
    Invoice.objects.filter(pk=instance.invoice_id).update(
        amount=InvoiceItem.objects.filter(invoice=instance.invoice_id)
                                .aggregate(total=models.Sum("amount"))["total"] or 0
    )

    
class PaymentWebhookLog(models.Model):
    """
    Stores every webhook event received from payment processors.
    Useful for auditing, debugging, and preventing duplicate processing.
    """
    id = models.CharField(primary_key=True, max_length=50, default=generate_custom_id, editable=False)
    processor = models.CharField(max_length=50)
    event_type = models.CharField(max_length=100, blank=True)
    reference = models.CharField(max_length=100, blank=True)
    raw_payload = models.JSONField()
    status_code = models.IntegerField(default=200)
    processed = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    processed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'payment_webhook_logs'
        ordering = ['-created_at']

    def mark_processed(self):
        """Mark webhook as processed successfully."""
        self.processed = True
        self.processed_at = timezone.now()  
        self.save(update_fields=["processed", "processed_at"])

    def __str__(self):
        return f"{self.processor.upper()} - {self.event_type} - {self.reference or 'N/A'}"
    
    
class Transfers(models.Model):
    id = models.CharField(
        primary_key=True,
        max_length=50,
        default=generate_custom_id,
        editable=False,
    )
    user=models.ForeignKey(User,on_delete=models.CASCADE,null=True,blank=True)
    amount = models.IntegerField(default=0,blank=True)
    reference = models.CharField(max_length=100,default='', blank=True,)
    transfer_code = models.CharField(max_length=100,default='',blank=True,)
    date_time_added = models.DateTimeField(auto_now=True)
    is_approved = models.BooleanField(default=False)
    is_deleted = models.BooleanField(default=False)
    description = models.TextField(default='',max_length=1000,blank=True)
    currency = models.CharField(default='',max_length=10,blank=True)
    status = models.CharField(default='status',max_length=500,blank=True)
    recipient_code = models.CharField(max_length=200,default='',blank=True,)
    delete_reason = models.CharField(max_length=100,default='', blank=True,)



    class Meta:
        
        db_table = 'transfers'

    def __str__(self):
        return self.reference + ' '+ str(self.amount)

    def save(self,*args, **kwargs):
        super(Transfers,self).save( *args, **kwargs)
        self.formatted_amount = '{:,.2f}'.format(self.amount)
        if not self.reference:
            exist = True
            while exist:
                reference =f'{get_random_string(10)}' 
                try:                
                    Transfers.objects.get(reference=reference)

                except ObjectDoesNotExist:
                    self.reference=reference
                    exist = False
                    break
        super(Transfers,self).save()


    def delete(self):
        self.is_deleted = True

        super(Transfers,self).save()

class PartnerCommisions(models.Model):
    id = models.CharField(
        primary_key=True,
        max_length=50,
        default=generate_custom_id,
        editable=False,
    )
    user=models.ForeignKey(User,on_delete=models.CASCADE,null=True,blank=False)
    amount = models.IntegerField(default=0,blank=True)
    payment_ref = models.CharField(max_length=100,default='',blank=True,)
    date_time_added = models.DateTimeField(auto_now=True)
    is_deleted = models.BooleanField(default=False)
    comment = models.CharField(default='No Comment',max_length=500,blank=True)
    purpose = models.CharField(default='',max_length=500,blank=True)
    service = models.CharField(default='',max_length=500,blank=True)
    currency = models.CharField(default='',max_length=10,blank=True)
    payment = models.ForeignKey(Payment,on_delete=models.CASCADE,null=True,blank=True)
    is_paid = models.BooleanField(default=False)


    class Meta:
        
        db_table = 'partnercommisions'


    def __str__(self):
        return self.payment_ref + ' '+ str(self.amount)

    def save(self,*args, **kwargs):
        if not self.payment_ref:
            exist = True
            while exist:
                payment_ref = get_random_string(50)
                try:                
                    PartnerCommisions.objects.get(payment_ref=payment_ref)

                except ObjectDoesNotExist:
                    self.payment_ref=payment_ref
                    exist = False
                    break
        super(PartnerCommisions,self).save()




class Transaction(models.Model):

    class TransactionType(models.TextChoices):
        DEPOSIT = "deposit", "deposit"
        WITHDRAWAL = "withdrawal", "withdrawal"

    class Status(models.TextChoices):
        PENDING = "pending", "pending"
        COMPLETED = "completed", "completed"
        FAILED = "failed", "failed"
        CANCELLED = "cancelled", "cancelled"

    id = models.CharField(
        primary_key=True,
        max_length=50,
        default=generate_custom_id,
        editable=False,
    )

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="transactions"
    )

    transaction_type = models.CharField(
        max_length=12,
        choices=TransactionType.choices
    )

    amount = models.DecimalField(
        max_digits=12,
        decimal_places=2
    )
    status = models.CharField(
        max_length=10,
        choices=Status.choices,
        default=Status.PENDING
    )

    

    description = models.TextField(blank=True, null=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["user", "transaction_type"]),
            models.Index(fields=["status"]),
        ]

    def __str__(self):
        return f"{self.user} - {self.transaction_type} - {self.amount}"