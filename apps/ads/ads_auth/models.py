import os
from django.db import models
from django.contrib.auth.models import User
from django.db import models
from django.utils import timezone
from django.core.exceptions import ObjectDoesNotExist

from apps.utils.uuid_generator import generate_custom_id



GENDER_CHOICES = (
    ("male", "male"),
    ("female", "female"),

)
ACCOUNT_TOKEN_CHOICES = (
    ("activation", "activation"),
    ("recovery", "recovery"),
    ("password", "password"),
)


def upload_user_avatar(instance, filename):
    """ this function has to return the location to upload the file """
    return os.path.join('user\\files\\'+ instance.first_name + ' ' +instance.last_name+'\\avatar', filename)




class AdsProfile(models.Model):
    id = models.CharField(
        primary_key=True,
        max_length=50,
        default=generate_custom_id,
        editable=False,
    )
    
    user = models.OneToOneField(User,on_delete=models.CASCADE,null=True)
    avatar = models.ImageField(upload_to=upload_user_avatar, blank=True, null=True)
    phone_number = models.CharField(
        max_length=45, unique=True, blank=True, null=True)
    date_joined = models.DateTimeField(default=timezone.now)
    gender = models.CharField(choices=GENDER_CHOICES,
                              max_length=10, blank=True, null=True)
    access_pin = models.BooleanField(default=False)

    def __str__(self):
        return f"{self.user.first_name} {self.user.last_name}"


    def get_full_name(self):
        return f"{self.user.first_name} {self.user.last_name}"
    

class ConfirmationCodes(models.Model):
    id = models.CharField(
        primary_key=True,
        max_length=50,
        default=generate_custom_id,
        editable=False,
    )
    
    user= models.ForeignKey(User,on_delete=models.CASCADE,null=True,default='')
    
    code = models.TextField(max_length=500, default='',)
    purpose = models.CharField(max_length=100, default='',)
    hand_shake = models.TextField(max_length=500, default='',)
    is_used = models.BooleanField(default=False)


    class Meta:
        
        db_table = 'confirmationcodes'


    def __str__(self):
        return f'{self.user.first_name} {self.code}'
   




