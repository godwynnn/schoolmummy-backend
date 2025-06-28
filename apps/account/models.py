import os
from django.db import models
from django.db import models
from django.utils import timezone
from django.core.exceptions import ObjectDoesNotExist
from apps.account.managers import CustomUserManager
from apps.authentication.models import User
from apps.utils.files import upload_user_avatar
from apps.utils.uuid_generator import generate_custom_id




class Plan(models.Model):
    id = models.CharField(
        primary_key=True,
        max_length=50,
        default=generate_custom_id,
        editable=False,
    )
    
    user=models.ForeignKey(User,on_delete=models.SET_NULL,null=True,blank=False)
    name = models.CharField(default='',max_length=50)
    date_time_added = models.DateTimeField(auto_now_add=True)
    is_active = models.BooleanField(default=True)
    is_expired = models.BooleanField(default=False)
    price = models.FloatField(default=0)

    class Meta:
        
        db_table = 'plan'


    def __str__(self):
        return self.user.get_full_name() + ' '+ str(self.name)

    def save(self,*args,**kwargs):
        if self.name.lower() == 'basic':
            self.price=4000
        elif self.name.lower() == 'premium':
            self.price=7000
        super(Plan,self).save()

