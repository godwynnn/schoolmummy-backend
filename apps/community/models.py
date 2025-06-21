from django.db import models
import secrets
from apps.authentication.models import User
from django.core.exceptions import ObjectDoesNotExist

# Create your models here.
def generate_short_id(length):
    return ''.join(secrets.choice('0123456789') for _ in range(length))
    

class Status(models.Model):
    user = models.ForeignKey(User, on_delete=models.SET_NULL,null=True,)
    uuid = models.CharField(
        max_length=50,
        default='',
        editable=False,
        unique=True
    )
    comment = models.TextField(max_length=2000,blank=True,default='')
    date_time_added = models.DateTimeField(auto_now_add=True,null=True)
    date_time_modified = models.DateTimeField(auto_now=True)
    liked_by = models.ManyToManyField(User,default='',blank=True, related_name='status_liked_by')
    viewed_by = models.ManyToManyField(User,default='',blank=True,related_name='status_viewed_by')

    class Meta:
        db_table = 'statuses'
    
    def save(self,*args,**kwargs):
        while True:
            uuid = generate_short_id(20)
            try:
                Status.objects.get(uuid=uuid)
            except ObjectDoesNotExist:
                self.uuid  = uuid 
                break
        return super(Status,self).save(*args,**kwargs)

class Space(models.Model):
    user = models.ForeignKey(User, on_delete=models.SET_NULL,null=True,)
    uuid = models.CharField(
        max_length=50,
        default='',
        editable=False,
        unique=True
    )
    name = models.CharField(default='',max_length=200)
    statuses = models.ManyToManyField(Status,default='',blank=True)
    date_time_added = models.DateTimeField(auto_now_add=True,null=True)
    date_time_modified = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'spaces'

    def save(self,*args,**kwargs):
        while True:
            uuid = generate_short_id(20)
            try:
                Space.objects.get(uuid=uuid)
            except ObjectDoesNotExist:
                self.uuid  = uuid 
                break
        return super(Space,self).save(*args,**kwargs)
    

    

class Comment(models.Model):
    text = models.TextField(max_length=2000,blank=True,default='')
    user = models.ForeignKey(User, on_delete=models.SET_NULL,null=True,)
    uuid = models.CharField(
        max_length=50,
        default='',
        editable=False,
        unique=True,
        
    )
    status =  models.ForeignKey(Status, on_delete=models.SET_NULL,null=True, related_name='status')
    is_deleted = models.BooleanField(default=False)
    date_time_added = models.DateTimeField(auto_now_add=True,null=True)
    date_time_modified = models.DateTimeField(auto_now=True)
    liked_by = models.ManyToManyField(User,default='',blank=True, related_name='liked_by')
    viewed_by = models.ManyToManyField(User,default='',blank=True,related_name='viewed_by')
    class Meta:
        db_table = 'comments'


    def save(self,*args,**kwargs):
        while True:
            uuid = generate_short_id(20)
            try:
                Comment.objects.get(uuid=uuid)
            except ObjectDoesNotExist:
                self.uuid  = uuid 
                break
        return super(Comment,self).save(*args,**kwargs)
    

class Reply(models.Model):
    text = models.TextField(max_length=2000,blank=True,default='')
    user = models.ForeignKey(User, on_delete=models.SET_NULL,null=True,)
    comment = models.ForeignKey(Comment, on_delete=models.SET_NULL,null=True,)
    uuid = models.CharField(
        max_length=50,
        default='',
        editable=False,
        unique=True
    )
    status =  models.ForeignKey(Status, on_delete=models.SET_NULL,null=True,)
    is_deleted = models.BooleanField(default=False)
    date_time_added = models.DateTimeField(auto_now_add=True,null=True)
    date_time_modified = models.DateTimeField(auto_now=True)
    liked_by = models.ManyToManyField(User,default='',blank=True,related_name='reply_liked')
    
    class Meta:
        db_table = 'replies'

    def save(self,*args,**kwargs):
        while True:
            uuid = generate_short_id(20)
            try:
                Reply.objects.get(uuid=uuid)
            except ObjectDoesNotExist:
                self.uuid  = uuid 
                break
        return super(Reply,self).save(*args,**kwargs)