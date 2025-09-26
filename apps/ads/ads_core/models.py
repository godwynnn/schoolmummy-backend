from datetime import datetime
import os
from django.core.exceptions import ObjectDoesNotExist
from django.db import models
from tinymce.models import HTMLField
from django.contrib.auth.models import User
from django.utils.crypto import get_random_string
from apps.ads.ads_pay.models import AdsPayments
import datetime
from dateutil.relativedelta import *

from apps.utils.uuid_generator import generate_custom_id


def getproductid(cls):
    exist = True
    while exist:
        website_id = get_random_string(10).upper()
        try:                
            cls.objects.get(website_id=website_id)
        except ObjectDoesNotExist:
            exist = False
            return website_id
        


class RequestAnalytics(models.Model):
    id = models.CharField(
        primary_key=True,
        max_length=50,
        default=generate_custom_id,
        editable=False,
    )
    
    count = models.IntegerField(default=0)
    date_added = models.DateField(auto_created=True,null=True)

    def __str__(self) -> str:
        return f'{self.date_added} {self.count}'




class Website(models.Model):
    id = models.CharField(
        primary_key=True,
        max_length=50,
        default=generate_custom_id,
        editable=False,
    )
    
    date_time_added = models.DateTimeField(auto_now_add=True,null=True, blank=True)
    link = models.TextField(default='',max_length=1000,blank=True)
    domain_name = models.CharField(max_length=200,default='',blank=True)
    resource_url = models.URLField(default='',blank=True)
    business_name = models.CharField(max_length=200,default='',blank=True)
    description = HTMLField(default='')
    admin_email = models.EmailField(default='')
    admin_full_name = models.CharField(max_length=500,default='',blank=True)
    status = models.CharField(max_length=100, default='queued',blank=False)
    date_time_added = models.DateTimeField(auto_now_add=True,null=True, blank=True)
    expected_completion_date = models.DateField(null=True, blank=True)
    completion_date = models.DateTimeField(null=True, blank=True)
    launch_date = models.DateTimeField(null=True,blank=True)
    is_approved = models.BooleanField(default=False)
    maintenance_mode = models.BooleanField(default=True)
    is_expired = models.BooleanField(default=False)
    is_completed = models.BooleanField(default=False)
    is_active = models.BooleanField(default=False)
    date_reactivated= models.DateTimeField(null=True, blank=True)
    is_launched = models.BooleanField(default=False)
    inactive_cause = models.CharField(max_length=200,default='',blank=True)
    inactive_notified = models.BooleanField(default=False)
    inactive_notification_count = models.IntegerField(default=0)
    hosting_amount = models.IntegerField(default=0)
    hosting_is_expired = models.BooleanField(default=False)
    domain_name_purchase_date = models.DateField(null=True,auto_now=True)
    domain_name_expiry_date = models.DateField(null=True,auto_now=True)
    domain_name_expiry_notified = models.BooleanField(default=False)
    hosting_expiry_notified = models.BooleanField(default=False)
    domain_name_expiry_notification_count = models.IntegerField(default=0)
    hosting_expiry_notification_count = models.IntegerField(default=0)
    hosting_expiry_notification_date = models.DateField(null=True,auto_now=True)
    domain_name_expiry_notification_date = models.DateField(null=True,auto_now=True)

    class Meta:
        
        db_table = 'website'


    def __str__(self):
        try:
            return f"{self.business_name}"
        except Exception:
            return str(self.id)
        
    def save(self,*args,**kwargs):

        super(Website,self).save()




class HostingInvoice(models.Model):
    id = models.CharField(
        primary_key=True,
        max_length=50,
        default=generate_custom_id,
        editable=False,
    )
    
    payment = models.ForeignKey(AdsPayments,null=True,on_delete=models.SET_NULL,  default='', blank=True,max_length=200)
    payment_ref = models.CharField(max_length=100, default='',blank=True,)
    date_time_added = models.DateTimeField(auto_now_add=True,null=True, blank=True)
    start_date = models.DateField(null=True)
    expiry_date = models.DateField(null=True)
    is_expired = models.BooleanField(default=False)
    is_active = models.BooleanField(default=False)
    is_used = models.BooleanField(default=False)
    unpaid_notification_sent = models.BooleanField(default=False)
    unpaid_notification_count = models.IntegerField(default=0)
    invoice_notification_sent = models.BooleanField(default=False)
    expire_notification_count = models.IntegerField(default=0)
    expire_notification_sent = models.BooleanField(default=False)
    receipt_sent = models.BooleanField(default=False)
    amount = models.IntegerField(default=0)


    class Meta:
        
        db_table = 'hostinginvoice'


    def __str__(self):
        try:
            return f"{self.start_date.month}, {self.start_date.year} Payment"
        except Exception:
            return str(self.id)
        

    def save(self,*args,**kwargs):
        try:
            self.payment_ref=self.payment.payment_ref
        except Exception:
            pass
        if self.amount:
            pass
        else:
            self.amount = Website.objects.first().hosting_amount
        super(HostingInvoice,self).save()


    def dispatch(self):
        if self.expiry_date < datetime.datetime.now().date():
            self.is_active = False
            self.is_expired = True
        else:
            unpaid = HostingInvoice.objects.filter(payment__is_paid = False or None).exists()
            if unpaid:
                pass
            else:
                self.is_active = True
                self.is_expired = False
                self.is_used = True
                Website.objects.filter().update(status = 'active')
        self.save()


