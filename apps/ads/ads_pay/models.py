from django.db import models
from django.urls import reverse
from django.contrib.auth.models import User
from django.forms import ModelForm
from django import forms
import datetime
from random import random
from tinymce.models import HTMLField
from django.conf import settings
from django.core.exceptions import ObjectDoesNotExist
# from users import models as cmodels
from django.utils.timezone import now
from django.utils.crypto import get_random_string

from apps.utils.uuid_generator import generate_custom_id


class AdsPayments(models.Model):
    id = models.CharField(
        primary_key=True,
        max_length=50,
        default=generate_custom_id,
        editable=False,
    )
    
    # user=models.ForeignKey(User,on_delete=models.SET_NULL,null=True,blank=True)
    amount = models.FloatField(default=0,blank=True)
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
    status = models.CharField(default='pending',max_length=500,blank=True)
    is_paid = models.BooleanField(default=False)
    is_clicked = models.BooleanField(default=False)
    delete_reason = models.CharField(max_length=100,default='', blank=True,)

    class Meta:
        
        db_table = 'adspayments'


    def __str__(self):
        return self.payment_id + ' '+ str(self.amount)

    def save(self,*args, **kwargs):
        self.formatted_amount = '{:,.2f}'.format(self.amount)
        if not self.payment_id:
            exist = True
            while exist:
                payment_id = get_random_string(50)
                try:                
                    AdsPayments.objects.get(payment_id=payment_id)

                except ObjectDoesNotExist:
                    self.payment_id=payment_id
                    exist = False
                    break
        super(AdsPayments,self).save()

    def delete(self):
        self.is_deleted = True

        super(AdsPayments,self).save()