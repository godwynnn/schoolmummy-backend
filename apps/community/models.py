from django.db import models
import secrets
from apps.authentication.models import User
from django.core.exceptions import ObjectDoesNotExist

# Create your models here.
def generate_short_id(length=20):
    # return ''.join(secrets.choice('0123456789') for _ in range(length))
    while True:
        uuid = ''.join(secrets.choice('0123456789') for _ in range(length))
        try:
            Status.objects.get(uuid=uuid)
        except ObjectDoesNotExist:
            return uuid  
            break

class Status(models.Model):
    user = models.ForeignKey(User, on_delete=models.SET_NULL,null=True,)
    uuid = models.CharField(
        max_length=50,
        default=generate_short_id,
        editable=False,
        unique=True
    )
    comment = models.TextField(max_length=2000,blank=True,default='')
    date_time_added = models.DateTimeField(auto_now_add=True,null=True)
    date_time_modified = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'statuses'
    

class Space(models.Model):
    user = models.ForeignKey(User, on_delete=models.SET_NULL,null=True,)
    name = models.CharField(default='',max_length=200)
    statuses = models.ManyToManyField(Status,default='',blank=True)
    date_time_added = models.DateTimeField(auto_now_add=True,null=True)
    date_time_modified = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'spaces'