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



class Wallets(models.Model):
    user = models.OneToOneField(User,on_delete=models.CASCADE,null=True,blank=True)
    balance = models.IntegerField(default=0,blank=True)
    date_time_added = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return self.user.get_full_name()

    class Meta:
        
        db_table = 'wallets'


    # def save(self,*args,**kwargs):
  
    #     super(Wallet,self).save()


class Currency(models.Model):
    name = models.CharField(default='',max_length=10,blank=True)
    symbol = models.CharField(default='',max_length=10,blank=True)

    def __str__(self) -> str:
        return self.name



class Banks(models.Model):
    name = models.CharField(default='',max_length=200,blank=True)
    code = models.CharField(default='',max_length=200,blank=True)
    logo = models.FileField(upload_to='banks/logos/', max_length=10,blank=True)

    def __str__(self) -> str:
        return self.name


    class Meta:
        
        db_table = 'banks'

class Payments(models.Model):
    user=models.ForeignKey(User,on_delete=models.SET_NULL,null=True,blank=True)
    amount = models.IntegerField(default=0,blank=True)
    screenshot = models.ImageField(blank=True,default='')
    payment_ref = models.CharField(max_length=100,default='', blank=True,)
    payment_id = models.CharField(max_length=100,default='',blank=True,)
    date_time_added = models.DateTimeField(auto_now_add=True)
    date_time_approved = models.DateTimeField(null=True)
    date_time_paid = models.DateTimeField(null=True)
    updated = models.BooleanField(default=False)
    approved = models.BooleanField(default=False)
    is_deleted = models.BooleanField(default=False)
    type = models.CharField(max_length =225, choices=(('cheque','Cheque'), ('bank transfer','Bank transfer'),('online','Online'), ('pos','P.O.S')), default='',blank=False)
    comment = models.CharField(default='No Comment',max_length=500,blank=True)
    purpose = models.CharField(default='',max_length=500,blank=True)
    service = models.CharField(default='',max_length=500,blank=True)
    currency = models.CharField(default='',max_length=10,blank=True)
    status = models.CharField(default='created',max_length=500,blank=True)
    # service = models.ForeignKey(Services,on_delete=models.SET_NULL,null=True,blank=True)
    delete_reason = models.CharField(max_length=100,default='', blank=True,)

    class Meta:
        
        db_table = 'payments'


    def __str__(self):
        return self.payment_id + ' '+ str(self.amount)

    def save(self,*args, **kwargs):
        self.formatted_amount = '{:,.2f}'.format(self.amount)
        if not self.payment_id:
            exist = True
            while exist:
                payment_id = get_random_string(50)
                try:                
                    Payments.objects.get(payment_id=payment_id)

                except ObjectDoesNotExist:
                    self.payment_id=payment_id
                    exist = False
                    break
        super(Payments,self).save()

    def delete(self):
        self.is_deleted = True

        super(Payments,self).save()

class Transfers(models.Model):
    user=models.ForeignKey(User,on_delete=models.SET_NULL,null=True,blank=True)
    amount = models.IntegerField(default=0,blank=True)
    transfer_ref = models.CharField(max_length=100,default='', blank=True,)
    transfer_id = models.CharField(max_length=100,default='',blank=True,)
    date_time_added = models.DateTimeField(auto_now_add=True)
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
    user=models.ForeignKey(User,on_delete=models.SET_NULL,null=True,blank=False)
    amount = models.IntegerField(default=0,blank=True)
    payment_ref = models.CharField(max_length=100,default='',blank=True,)
    date_time_added = models.DateTimeField(auto_now_add=True)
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

