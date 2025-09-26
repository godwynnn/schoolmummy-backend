import secrets
import smtplib
import ssl
import string
import threading
from time import sleep
from typing import Iterable
from django.db import models
from tinymce.models import HTMLField
from django.contrib.auth.models import User
from django.template.loader import render_to_string
from apps.ads.ads_pay.models import AdsPayments
from apps.dashboard.models import Profile
from apps.pay.models import Payments
from apps.utils.email_sender import login_server, prepare_message, send_personalized_broadcast_mail, sendmail
from apps.utils.uuid_generator import generate_custom_id
from bluemaxacademy import settings
from django.core.exceptions import ObjectDoesNotExist
# Create your models here.



def get_all_receivers(email:'Email'):
    receiver_ids = []
    other_email_addresses = []
    if email.other_email_addresses:
        other_email_addresses = email.other_email_addresses.replace(' ','').split(',')
    receiving_categories = email.send_to_categories.replace(' ','').split(',')
    expected_categories = ['verified','unverified','paid','unpaid']
    receiver_users = []
    if email.send_to_all:
        receiver_users = User.objects.filter(is_superuser=False)
    else:
        if len(receiving_categories) > 0:
            for category in receiving_categories:
                if category.lower() in expected_categories:
                    if category == expected_categories[0]:
                        verified_users = list(User.objects.filter(is_active = True))
                        receiver_users+=verified_users

                    if category == expected_categories[1]:
                        unverified_users = list(User.objects.filter(is_active = False))
                        receiver_users+=unverified_users

                    if category == expected_categories[2]:
                        paid_profiles = Profile.objects.filter(paid_initial=True)
                        for profile in paid_profiles:
                            receiver_ids.append(profile.user.pk)
                    if category == expected_categories[3]:
                        unpaid_profiles = Profile.objects.filter(paid_initial=False)
                        for profile in unpaid_profiles:
                            receiver_ids.append(profile.user.pk)
    for user in receiver_users:
        receiver_ids.append(str(user.pk))    
    receiver_ids = list(set(receiver_ids))
    return other_email_addresses,receiver_ids



class Email(models.Model):
    id = models.CharField(
        primary_key=True,
        max_length=50,
        default=generate_custom_id,
        editable=False,
    )
    
    send_to_all = models.BooleanField(default=False,verbose_name = 'Send to every user on database')
    send_to_categories = models.CharField(default='',max_length=500,blank=True,
        verbose_name='Enter comma separated categories of users that should receive this email e.g of categories are verified, paid, unpaid, unverified',)
    other_email_addresses = models.TextField(max_length=10000, blank=True,
        default='',verbose_name="Other email addresses separated by commas")
    subject = models.CharField(max_length=500,default='')
    message = HTMLField()
    is_personalized = models.BooleanField(default=False,verbose_name='Should this email be personalized? i.e Do you want user first names attached to the email?')
    date_time_added = models.DateTimeField(auto_now=True)
    approval_code_sent = models.BooleanField(default=False)
    def __str__(self) -> str:
        return self.subject


    # def send_approval_code(self):
    #     approval_code_context = {}
    #     other_email_addresses, receiver_ids =get_all_receivers(self)
    #     cost = str(len(other_email_addresses+receiver_ids)* 0.0005)
    #     code = ''.join(secrets.choice(string.digits) for x in range(6))
    #     approval_code_context['code'] = code
    #     approval_code_context['cost'] = cost
    #     approval_code_context['email'] = self
    #     admin_message = render_to_string('ads_email/admin_approval_code_notification.html',approval_code_context)
    #     ScheduledEmail.objects.get_or_create(email=self,other_email_addresses=','.join(other_email_addresses), receiver_ids=','.join(receiver_ids))
    #     ApprovalCode.objects.get_or_create(email = self, code = code)
    #     threading.Thread(target=sendmail,args=(['info.chinecherem@gmail.com'],admin_message, admin_message, 'New Email Approval code')).start()
    #     client_message = render_to_string('ads_email/client_approval_code_invoice.html',approval_code_context)
    #     threading.Thread(target=sendmail,args=(['info@bluemaxacademy.com'],client_message, client_message, 'New Email Approval code')).start()


    # def save(self, *args,**kwargs):

    #     super(Email, self).save()
        


class ApprovalCode(models.Model):
    id = models.CharField(
        primary_key=True,
        max_length=50,
        default=generate_custom_id,
        editable=False,
    )
    
    email = models.ForeignKey(Email,on_delete=models.CASCADE, default='')
    code = models.CharField(default='',max_length=10)
    is_used = models.BooleanField(default=False)
    email_sent = models.BooleanField(default=False)


class ScheduledEmail(models.Model):
    id = models.CharField(
        primary_key=True,
        max_length=50,
        default=generate_custom_id,
        editable=False,
    )
    
    is_completed = models.BooleanField(default=False)
    email = models.ForeignKey(Email,on_delete=models.CASCADE, default='')
    approval_code = models.CharField(max_length=10,default='',blank=True)
    receiver_ids = models.TextField(max_length=1000000,blank=True,default='',auto_created=True,editable=False)
    other_email_addresses = models.TextField(max_length=1000000,blank=True,default='',auto_created=True,editable=False)
    successful_other_email_addresses_array = models.TextField(max_length=1000000,blank=True,default='',auto_created=True,editable=False)
    successful_ids_array = models.TextField(max_length=1000000,blank=True,default='',auto_created=True,editable=False)
    failed_array = models.TextField(max_length=1000000,blank=True,default='',auto_created=True,editable=False)
    pending_ids = models.TextField(max_length=1000000,blank=True,default='',auto_created=True,editable=False)
    pending_emails = models.TextField(max_length=1000000,blank=True,default='',auto_created=True,editable=False)
    email_sent = models.IntegerField(default=0,blank=True)
    cost = models.FloatField(default=0)


    def __str__(self) -> str:
        return self.email.subject

    def set_pending_id(self):
        pending_ids= self.pending_ids.split(',')
        successful_ids = self.successful_ids_array.split(',')
        for id in self.receiver_ids.split(','):
            if id not in successful_ids and id not in pending_ids:
                self.pending_ids = pending_ids.append(id)
        for id in pending_ids:
            if id in successful_ids:
                pending_ids.remove(id)
        self.pending_ids = ','.join(pending_ids)
        super(ScheduledEmail, self).save()

    def set_pending_other_email_addresses(self):
        pending_emails= self.pending_emails.split(',')
        successful_emails = self.successful_other_email_addresses_array.split(',')
        for email in self.other_email_addresses.split(','):
            if email not in successful_emails and email not in pending_emails:
                self.pending_emails = pending_emails.append(email)
        for email in pending_emails:
            if email in successful_emails:
                pending_emails.remove(email)
        self.pending_emails = ','.join(pending_emails)
        super(ScheduledEmail, self).save()


    def set_receivers(self):
        if len(self.receiver_ids.split(',')) == self.email_sent:
            self.is_completed = True        
        super(ScheduledEmail, self).save()
        threading.Thread(target=self.set_pending_id).start()
        threading.Thread(target=self.set_pending_other_email_addresses).start()        

    def save(self, *args,**kwargs):
        self.email_sent = len(self.successful_ids_array.split(','))+len(self.successful_other_email_addresses_array)
        super(ScheduledEmail, self).save()
        threading.Thread(target=self.set_receivers).start()        






class EmailInvoice(models.Model):
    id = models.CharField(
        primary_key=True,
        max_length=50,
        default=generate_custom_id,
        editable=False,
    )
    
    scheduled_email = models.ForeignKey(ScheduledEmail,null=True,on_delete=models.SET_NULL,  default='', blank=True,max_length=200)
    payment = models.ForeignKey(AdsPayments,null=True,on_delete=models.SET_NULL,  default='', blank=True,max_length=200)
    payment_ref = models.CharField(max_length=100, default='',blank=True,)
    date_time_added = models.DateTimeField(auto_now_add=True,null=True, blank=True)
    is_active = models.BooleanField(default=False)
    is_used = models.BooleanField(default=False)
    unpaid_notification_sent = models.BooleanField(default=False)
    unpaid_notification_count = models.IntegerField(default=0)
    invoice_notification_sent = models.BooleanField(default=False)
    receipt_sent = models.BooleanField(default=False)
    amount = models.FloatField(default=0)


    class Meta:
        
        db_table = 'emailinvoice'


    def __str__(self):
        try:
            return f"{self.scheduled_email.email.subject}, {self.scheduled_email.cost}"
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
            self.amount = self.scheduled_email.cost
        super(EmailInvoice,self).save()