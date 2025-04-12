import os
from django.db import models

# Create your models here.
from codecs import decode
from random import random
from django.db import models
from django.utils import timezone
from django.contrib.auth.models import AbstractBaseUser, PermissionsMixin
import uuid
from django.core.exceptions import ObjectDoesNotExist
from apps.accounts.managers import CustomUserManager
from apps.utils.files import upload_user_avatar




ACCOUNT_TOKEN_CHOICES = (
    ("activation", "activation"),
    ("recovery", "recovery"),
    ("password", "password"),
)



class User(AbstractBaseUser, PermissionsMixin):
    id = models.UUIDField(default=uuid.uuid4, editable=False,
                          unique=True, primary_key=True)
    first_name = models.CharField(verbose_name=(("First name")), blank=True, null=True, max_length=300)
    last_name = models.CharField(verbose_name=(("Last name")), blank=True, null=True, max_length=300)
    username = models.CharField(verbose_name=(("Username")), blank=True, null=True, max_length=300)
    avatar = models.ImageField(upload_to=upload_user_avatar, blank=True, null=True)
    email = models.EmailField(verbose_name=(("Email address")), unique=True)

    is_staff = models.BooleanField(default=False)
    is_active = models.BooleanField(default=False)
    date_joined = models.DateTimeField(default=timezone.now)   
    access_pin = models.BooleanField(default=False)
    user_id = models.CharField(verbose_name=(("User id")),default='', blank=True, null=True, max_length=300)
    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = []
    objects = CustomUserManager()
    referred_by = models.CharField(blank=True, null=True, max_length=300)
    referral_count = models.IntegerField(default=0,blank=True)

    def __str__(self):
        return str(self.email)


    def get_full_name(self):
        return f"{self.first_name} {self.last_name}"
    

    def save(self,*args,**kwargs):
        if not self.user_id:
            exist = True
            while exist:
                nums = '0123456789'
                tempnums = ''
                lalph = 'abcdefghijklmnopqrstuvwxyz'
                ualph = lalph.upper()
                tempualph = ''

                for num in range(0,len(nums)):
                    tempnums +=nums[round((random()-0.5)*len(nums))]

                for num in range(0,len(ualph)):
                    tempualph +=ualph[round((random()-0.5)*len(ualph))]
                temporary_id = tempnums[0:3]+tempualph[0:3]
                user_id = 'A'+temporary_id

                try:                
                    User.objects.get(user_id=user_id)

                except ObjectDoesNotExist:
                    self.user_id=user_id
                    exist = False
                    break
        super(User,self).save()

class ConfirmationCodes(models.Model):
    user= models.ForeignKey(User,on_delete=models.CASCADE,null=True,default='')
    id = models.BigAutoField(primary_key=True)
    code = models.TextField(max_length=500, default='',)
    purpose = models.CharField(max_length=100, default='',)
    hand_shake = models.TextField(max_length=500, default='',)
    is_used = models.BooleanField(default=False)


    class Meta:
        
        db_table = 'confirmationcodes'


    def __str__(self):
        return f'{self.user.first_name} {self.code}'
   




