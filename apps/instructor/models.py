from django.db import models
from apps.academy.models import Campus, SchoolClass, School,Section, Subject
from apps.authentication.models import User
from apps.utils.uuid_generator import generate_custom_id
from apps.pay.models import Invoice
from django.utils import timezone
from django.core.exceptions import ValidationError

# Create your models here.


class TeacherSchoolProfile(models.Model):
    id = models.CharField(
        primary_key=True,
        max_length=50,
        default=generate_custom_id,
        editable=False,
    )
    user = models.ForeignKey(User, models.CASCADE, default=None, blank=True, null=True)
    school = models.ForeignKey(School,models.CASCADE,null=True, default=None, blank=True,related_name='teacher_school_profiles')
    date_time_added = models.DateTimeField(auto_now=True,null=True, blank=True)
    is_admin = models.BooleanField(default=False)
    campuses = models.ManyToManyField(Campus,blank=True, default='')
    is_deleted = models.BooleanField(default=False)
    class Meta:
        
        db_table = 'teacher_school_profiles'


    def __str__(self):
        try:
            return f"{self.user.first_name} {self.school.name}"
        except Exception:
            return str(self.id)

    # def save(self,*args,**kwargs):
    #     try:
    #         self.payment_ref=self.payment.payment_ref
    #     except Exception:
    #         pass

    #     super(Applications,self).save()
    # def delete(self,*args,**kwargs):
    #     self.is_deleted = True
    #     super(TeacherSchoolProfile,self).save()



class TeacherCampusProfile(models.Model):
    id = models.CharField(
        primary_key=True,
        max_length=50,
        default=generate_custom_id,
        editable=False,
    )    
    user = models.ForeignKey(User, models.CASCADE, default=None, blank=True, null=True)
    school_profile = models.ForeignKey(TeacherSchoolProfile,models.CASCADE,null=True, default=None, blank=True, related_name='campus_profile')
    date_time_added = models.DateTimeField(auto_now=True,null=True, blank=True)
    section = models.ForeignKey(Section, on_delete=models.SET_NULL,null=True, default=None)
    campus = models.ForeignKey(Campus,models.CASCADE,null=True, blank=True, default=None)
    is_admin = models.BooleanField(default=False)
    is_deleted = models.BooleanField(default=False)

    class Meta:
        
        db_table = 'teacher_campus_profile'


    def __str__(self):
        try:
            return f"{self.user.first_name} {self.campus.name}"
        except Exception:
            return str(self.id)

    # def save(self,*args,**kwargs):
    #     try:
    #         self.payment_ref=self.payment.payment_ref
    #     except Exception:
    #         pass

    #     super(Applications,self).save()
    def delete(self,*args,**kwargs):
        self.is_deleted = True
        super(TeacherCampusProfile,self).save()


class TeacherClassProfile(models.Model):
    id = models.CharField(
        primary_key=True,
        max_length=50,
        default=generate_custom_id,
        editable=False,
    )
    
    
    user = models.ForeignKey(User, models.CASCADE, default=None, blank=True, null=True)
    school = models.ForeignKey(School,models.CASCADE,null=True, default='', blank=True,)
    date_time_added = models.DateTimeField(auto_now=True,null=True, blank=True)
    campus = models.ForeignKey(Campus,models.CASCADE,null=True, blank=True, default='')
    subjects = models.ManyToManyField(Subject, default='',blank=True)
    school_class = models.ForeignKey(SchoolClass,models.CASCADE,null=True, default='',blank=True)
    is_deleted = models.BooleanField(default=False)

    class Meta:
        
        db_table = 'teacher_class_profile'


    def __str__(self):
        try:
            return f"{self.user.first_name} {self.school.name}"
        except Exception:
            return str(self.id)

    # def save(self,*args,**kwargs):
    #     try:
    #         self.payment_ref=self.payment.payment_ref
    #     except Exception:
    #         pass

    #     super(Applications,self).save()
    def delete(self,*args,**kwargs):
        self.is_deleted = True
        super(TeacherClassProfile,self).save()



class JoinRequest(models.Model):
    id = models.CharField(
        primary_key=True,
        max_length=50,
        default=generate_custom_id,
        editable=False,
    )
    
    user=models.ForeignKey(User,on_delete=models.CASCADE,null=True,blank=False)
    school=models.ForeignKey(School,on_delete=models.CASCADE,null=True,blank=False)
    date_time_added = models.DateTimeField(auto_now=True)
    is_accepted = models.BooleanField(default=False)
    is_rejected = models.BooleanField(default=False)
    is_deleted = models.BooleanField(default=False)

    class Meta:
        
        db_table = 'joinrequests'


    def __str__(self):
        return self.user.get_full_name() + ' '+ str(self.school.name)

    # def save(self,*args,**kwargs):
    #     if self.name == 'Standard':
    #         self.price=5000
    #     super(JoinRequest,self).save()

    # def delete(self,*args,**kwargs):
    #     self.is_deleted = True
    #     super(JoinRequest,self).save()





class Contract(models.Model):

    STATUS_PENDING = "pending"
    STATUS_ACCEPTED = "accepted"
    STATUS_REJECTED = "rejected"
    STATUS_COMPLETED = "completed"
    STATUS_CANCELLED = "cancelled"

    STATUS_CHOICES = (
        (STATUS_PENDING, "Pending"),
        (STATUS_ACCEPTED, "Accepted"),
        (STATUS_REJECTED, "Rejected"),
        (STATUS_COMPLETED, "Completed"),
        (STATUS_CANCELLED, "Cancelled"),
    )

    id = models.CharField(
        primary_key=True,
        max_length=50,
        default=generate_custom_id,
        editable=False
    )

    invoice = models.OneToOneField(
        Invoice,
        on_delete=models.CASCADE,
        related_name="teacher_invoice",
        null=True,blank=True
    )


    # Who is involved
    teacher = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="service_requests",
        null=True,blank=True
    )

    parent = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="requested_services",
        null=True,blank=True
    )

    # Child info
    child = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="child_service",
        null=True,blank=True
        
    )


    # Service details
    subject = models.CharField(max_length=100)
    description = models.TextField(blank=True, null=True)
    
    requested_start_date = models.DateTimeField(null=True, blank=True)
    requested_end_date = models.DateTimeField(null=True, blank=True)

    sessions_per_week = models.PositiveIntegerField(default=1)
    # session_duration_minutes = models.PositiveIntegerField(default=60)

    #In Hours
    duration=models.IntegerField(default=0,null=True,blank=True)
    teacher_notified=models.BooleanField(default=False)

    # Financial (optional — used before invoice creation) Hourly
    proposed_rate = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
        help_text="Proposed rate per session"
    )

    amount=models.DecimalField(
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
        help_text="Total Amount"
    )

    status = models.CharField(
        max_length=15,
        choices=STATUS_CHOICES,
        default=STATUS_PENDING
    )

   

    date_time_created = models.DateTimeField(default=timezone.now)
    date_time_updated = models.DateTimeField(auto_now=True)

    # def __str__(self):
    #     return f" {self.child.email} | {self.status}"


class TeacherInvoice(models.Model):

    STATUS_PENDING = "pending"
    # STATUS_SUCCESS = "success"
    # STATUS_FAILED = "failed"
    STATUS_APPROVED="approved"
    STATUS_CANCELLED="cancelled"

    STATUS_CHOICES = (
        (STATUS_PENDING, "pending"),
        # (STATUS_SUCCESS, "Success"),
        # (STATUS_FAILED, "Failed"),
        (STATUS_APPROVED, "approved"),
        (STATUS_CANCELLED, "cancelled"),
    )

    id = models.CharField(
        primary_key=True,
        max_length=50,
        default=generate_custom_id,
        editable=False
    )

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="teacher_invoices",
        null=True,blank=True
    )


    contract = models.ForeignKey(
        Contract,
        on_delete=models.CASCADE,
        related_name="teacher_contract",
        null=True,blank=True
    )

    

    description = models.CharField(
        max_length=255,
        default="Tuition Fee"
    )

    status = models.CharField(
        max_length=10,
        choices=STATUS_CHOICES,
        default=STATUS_PENDING
    )
    duration=models.IntegerField(default=0,null=True,blank=True)

    is_sent = models.BooleanField(default=False)
    sent_at = models.DateTimeField(null=True, blank=True)
    amount_received = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    amount_requested = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    date_time_created = models.DateTimeField(default=timezone.now)

    def __str__(self):
        return f"{self.id} | {self.contract.teacher.email} → {self.contract.parent.email} | {self.status}"


class TutorWithdrawal(models.Model):
    # STATUS_PENDING = "pending"
    # STATUS_APPROVED = "approved"
    # STATUS_REJECTED = "rejected"
    # STATUS_PAID = "paid"

    # STATUS_CHOICES = (
    #     (STATUS_PENDING, "Pending"),
    #     (STATUS_APPROVED, "Approved"),
    #     (STATUS_REJECTED, "Rejected"),
    #     (STATUS_PAID, "Paid"),
    # )

    id = models.CharField(
        primary_key=True,
        max_length=50,
        default=generate_custom_id,
        editable=False
    )

    teacher_invoice = models.OneToOneField(
        TeacherInvoice,
        on_delete=models.CASCADE,
        related_name="withdrawal",
        

    )

    teacher = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="withdrawals",
        null=True,blank=True
    )

    contract = models.ForeignKey(
        Contract,
        on_delete=models.CASCADE,
        related_name="withdrawals",
        null=True,blank=True
    )

    amount = models.DecimalField(
        max_digits=12,
        decimal_places=2
    )

    # status = models.CharField(
    #     max_length=10,
    #     choices=STATUS_CHOICES,
    #     default=STATUS_PENDING
    # )

    requested_at = models.DateTimeField(default=timezone.now)
    approved_at = models.DateTimeField(null=True, blank=True)
    paid_at = models.DateTimeField(null=True, blank=True)

    note = models.TextField(blank=True, null=True)

    def clean(self):
        # Ensure invoice is approved before withdrawal
        if self.teacher_invoice.status != TeacherInvoice.STATUS_APPROVED:
            raise ValidationError("Withdrawal can only be created for approved invoices.")

        # Ensure amount does not exceed invoice amount
        if self.amount > self.teacher_invoice.amount:
            raise ValidationError("Withdrawal amount cannot exceed invoice amount.")

    def __str__(self):
        return f"{self.id} | {self.teacher.email} | {self.amount} "