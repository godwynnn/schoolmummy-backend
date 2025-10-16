from email.policy import default
from django.db import models
from django.utils.text import slugify
from django.urls import reverse
from django.core.validators import (
    get_available_image_extensions,
    FileExtensionValidator,
)
from apps.authentication.models import User
from django.forms import ModelForm
from django import forms
import datetime
from django.shortcuts import get_object_or_404
from random import random
from tinymce.models import HTMLField
import os
import base64
from django.conf import settings
from django.core.exceptions import ObjectDoesNotExist
# from users import models as cmodels
from django.utils.timezone import now
from django.utils.crypto import get_random_string

from apps.utils.uuid_generator import generate_custom_id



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
    id = models.CharField(
        primary_key=True,
        max_length=50,
        default=generate_custom_id,
        editable=False,
    )
    name = models.CharField(default='',max_length=200,blank=True)
    code = models.CharField(default='',max_length=200,blank=True)
    logo = models.FileField(upload_to='banks/logos/', max_length=10,blank=True)

    def __str__(self) -> str:
        return self.name


    class Meta:
        
        db_table = 'banks'

class Payments(models.Model):
    id = models.CharField(
        primary_key=True,
        max_length=50,
        default=generate_custom_id,
        editable=False,
    )
    user=models.ForeignKey(User,on_delete=models.SET_NULL,null=True,blank=True)
    amount = models.IntegerField(default=0,blank=True)
    name=models.CharField(max_length=100,null=True,blank=True)
    screenshot = models.ImageField(blank=True,default='')
    reference = models.CharField(max_length=100,default='', blank=True,)
    date_time_added = models.DateTimeField(auto_now=True)
    date_time_approved = models.DateTimeField(null=True)
    date_time_paid = models.DateTimeField(null=True)
    updated = models.BooleanField(default=False)
    approved = models.BooleanField(default=False)
    is_deleted = models.BooleanField(default=False)
    is_paid = models.BooleanField(default=False)
    type = models.CharField(max_length =225, choices=(('cheque','Cheque'), ('bank transfer','Bank transfer'),('online','Online'), ('pos','P.O.S')), default='',blank=False)
    comment = models.CharField(default='No Comment',max_length=500,blank=True)
    purpose = models.CharField(default='',max_length=500,blank=True)
    service = models.CharField(default='',max_length=500,blank=True)
    currency = models.CharField(default='',max_length=10,blank=True)
    status = models.CharField(default='pending',choices=(('success','success'),('failed','failed'),('pending','pending')),max_length=500,blank=True)
    # service = models.ForeignKey(Services,on_delete=models.SET_NULL,null=True,blank=True)
    delete_reason = models.CharField(max_length=100,default='', blank=True,)

    class Meta:
        
        db_table = 'payments'


    def __str__(self):
        return self.reference + ' '+ str(self.amount)
    
    

    def save(self,*args, **kwargs):
        # self.formatted_amount = '{:,.2f}'.format(self.amount)
        if self.name.lower() == 'basic':
            self.amount=4000
        elif self.name.lower() == 'premium':
            self.amount=7000
        if not self.reference:
            exist = True
            while exist:
                reference = get_random_string(50)
                try:                
                    Payments.objects.get(reference=reference)

                except ObjectDoesNotExist:
                    self.reference=reference
                    exist = False
                    break
        
        super(Payments,self).save()

    def delete(self):
        self.is_deleted = True

        super(Payments,self).save()

class Transfers(models.Model):
    id = models.CharField(
        primary_key=True,
        max_length=50,
        default=generate_custom_id,
        editable=False,
    )
    user=models.ForeignKey(User,on_delete=models.SET_NULL,null=True,blank=True)
    amount = models.IntegerField(default=0,blank=True)
    transfer_ref = models.CharField(max_length=100,default='', blank=True,)
    transfer_id = models.CharField(max_length=100,default='',blank=True,)
    date_time_added = models.DateTimeField(auto_now=True)
    is_approved = models.BooleanField(default=False)
    is_deleted = models.BooleanField(default=False)
    description = models.TextField(default='',max_length=1000,blank=True)
    currency = models.CharField(default='',max_length=10,blank=True)
    status = models.CharField(default='status',max_length=500,blank=True)
    bank_code = models.CharField(default='',max_length=100,blank=True)
    bank_name = models.CharField(default='',max_length=100,blank=True)
    account_number = models.CharField(default='',blank=True,max_length=500)
    account_name = models.CharField(default='',blank=True,max_length=500)
    recipient_code = models.CharField(max_length=200,default='',blank=True,)
    delete_reason = models.CharField(max_length=100,default='', blank=True,)



    class Meta:
        
        db_table = 'transfers'

    def __str__(self):
        return self.transfer_id + ' '+ str(self.amount)

    def save(self,*args, **kwargs):
        super(Transfers,self).save( *args, **kwargs)
        self.formatted_amount = '{:,.2f}'.format(self.amount)
        if not self.transfer_id:
            exist = True
            while exist:
                transfer_id = get_random_string(50)
                try:                
                    Transfers.objects.get(transfer_id=transfer_id)

                except ObjectDoesNotExist:
                    self.transfer_id=transfer_id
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
    user=models.ForeignKey(User,on_delete=models.SET_NULL,null=True,blank=False)
    amount = models.IntegerField(default=0,blank=True)
    payment_ref = models.CharField(max_length=100,default='',blank=True,)
    date_time_added = models.DateTimeField(auto_now=True)
    is_deleted = models.BooleanField(default=False)
    comment = models.CharField(default='No Comment',max_length=500,blank=True)
    purpose = models.CharField(default='',max_length=500,blank=True)
    service = models.CharField(default='',max_length=500,blank=True)
    currency = models.CharField(default='',max_length=10,blank=True)
    payment = models.ForeignKey(Payments,on_delete=models.SET_NULL,null=True,blank=True)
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


class MonthlySubscription(models.Model):
    id = models.CharField(
        primary_key=True,
        max_length=50,
        default=generate_custom_id,
        editable=False,
    )
    
    user = models.ForeignKey(User, default='',on_delete=models.CASCADE, auto_created=True)
    payment = models.ForeignKey(Payments,null=True,on_delete=models.SET_NULL,  default='', blank=True,max_length=200 )
    date_time_added = models.DateTimeField(auto_now=True,null=True, blank=True)
    start_date = models.DateField(null=True)
    expiry_date = models.DateField(null=True)
    is_expired = models.BooleanField(default=False)
    is_active = models.BooleanField(default=False)
    is_used = models.BooleanField(default=False)
    expire_notification_sent = models.BooleanField(default=False)


    class Meta:
        
        db_table = 'monthlysubscriptions'


    def __str__(self):
        try:
            return f"{self.user.get_full_name()}"
        except Exception:
            return str(self.id)
        

    def save(self,*args,**kwargs):
        if self.expiry_date:
            if self.expiry_date < datetime.datetime.now().date():
                self.is_active = False
                self.is_expired = True  
                self.is_used = True  
            else:
                self.is_active = True
                self.is_expired = False  
                self.is_used = False  
        super(MonthlySubscription,self).save()
