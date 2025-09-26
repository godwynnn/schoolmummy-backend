import string
from django.db import models
import secrets
from apps.authentication.models import User
from django.core.exceptions import ObjectDoesNotExist

from apps.utils.uuid_generator import generate_custom_id


class Status(models.Model):
    id = models.CharField(
        primary_key=True,
        max_length=50,
        default=generate_custom_id,
        editable=False,
    )
    
    user = models.ForeignKey(User, on_delete=models.SET_NULL,null=True,)
    comment = models.TextField(max_length=2000,blank=True,default='')
    date_time_added = models.DateTimeField(auto_now_add=True,null=True)
    date_time_modified = models.DateTimeField(auto_now=True)
    liked_by = models.ManyToManyField(User,default='',blank=True, related_name='status_liked_by')
    viewed_by = models.ManyToManyField(User,default='',blank=True,related_name='status_viewed_by')

    class Meta:
        db_table = 'statuses'
    
    # def save(self,*args,**kwargs):
    #     while True:
    #         id = generate_custom_id()
    #         try:
    #             Status.objects.get(id=id)
    #         except ObjectDoesNotExist:
    #             self.id  = id 
    #             break
    #     return super(Status,self).save(*args,**kwargs)

class Space(models.Model):
    id = models.CharField(
        primary_key=True,
        max_length=50,
        default=generate_custom_id,
        editable=False,
    )
    
    user = models.ForeignKey(User, on_delete=models.SET_NULL,null=True,)
    name = models.CharField(default='',max_length=200)
    statuses = models.ManyToManyField(Status,default='',blank=True)
    date_time_added = models.DateTimeField(auto_now_add=True,null=True)
    date_time_modified = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'spaces'

    # def save(self,*args,**kwargs):
    #     while True:
    #         id = generate_custom_id()
    #         try:
    #             Space.objects.get(id=id)
    #         except ObjectDoesNotExist:
    #             self.id  = id 
    #             break
    #     return super(Space,self).save(*args,**kwargs)
    

    

class Comment(models.Model):
    id = models.CharField(
        primary_key=True,
        max_length=50,
        default=generate_custom_id,
        editable=False,
    )
    
    text = models.TextField(max_length=2000,blank=True,default='')
    user = models.ForeignKey(User, on_delete=models.SET_NULL,null=True,)
    status =  models.ForeignKey(Status, on_delete=models.SET_NULL,null=True, related_name='status')
    is_deleted = models.BooleanField(default=False)
    date_time_added = models.DateTimeField(auto_now_add=True,null=True)
    date_time_modified = models.DateTimeField(auto_now=True)
    liked_by = models.ManyToManyField(User,default='',blank=True, related_name='liked_by')
    viewed_by = models.ManyToManyField(User,default='',blank=True,related_name='viewed_by')
    class Meta:
        db_table = 'comments'


    # def save(self,*args,**kwargs):
    #     while True:
    #         id = generate_custom_id()
    #         try:
    #             Comment.objects.get(id=id)
    #         except ObjectDoesNotExist:
    #             self.id  = id 
    #             break
    #     return super(Comment,self).save(*args,**kwargs)
    

class Reply(models.Model):
    id = models.CharField(
        primary_key=True,
        max_length=50,
        default=generate_custom_id,
        editable=False,
    )
    
    text = models.TextField(max_length=2000,blank=True,default='')
    user = models.ForeignKey(User, on_delete=models.SET_NULL,null=True,)
    comment = models.ForeignKey(Comment, on_delete=models.SET_NULL,null=True,)
    status =  models.ForeignKey(Status, on_delete=models.SET_NULL,null=True,)
    is_deleted = models.BooleanField(default=False)
    date_time_added = models.DateTimeField(auto_now_add=True,null=True)
    date_time_modified = models.DateTimeField(auto_now=True)
    liked_by = models.ManyToManyField(User,default='',blank=True,related_name='reply_liked')
    
    class Meta:
        db_table = 'replies'

    # def save(self,*args,**kwargs):
    #     while True:
    #         id = generate_custom_id()
    #         try:
    #             Reply.objects.get(id=id)
    #         except ObjectDoesNotExist:
    #             self.id  = id 
    #             break
    #     return super(Reply,self).save(*args,**kwargs)