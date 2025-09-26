from django.db import models

from apps.academy.models import Campus, School, Subject
from apps.authentication.models import User
from apps.instructor.models import Teacher
from apps.utils.uuid_generator import generate_custom_id

# Create your models here.

class Job(models.Model):
    id = models.CharField(
        primary_key=True,
        max_length=50,
        default=generate_custom_id,
        editable=False,
    )
    
    id = models.CharField(
        primary_key=True,
        max_length=50,
        default=generate_custom_id,
        editable=False,
    )
    user = models.ForeignKey(User,on_delete=models.SET_NULL,null=True, default='',blank=True)
    title = models.CharField(default='',max_length=200,blank=True)
    description = models.TextField(default='',max_length=1000,blank=True)
    requirements = models.TextField(default='',max_length=1000,blank=True)
    type = models.CharField(default='',max_length=200,blank=True)
    mode = models.CharField(default='',max_length=200,blank=True)
    location = models.CharField(default='',max_length=200,blank=True)
    gender = models.CharField(default='',max_length=200,blank=True)
    subjects = models.ManyToManyField(Subject,default='',blank=True)
    school = models.ForeignKey(School,on_delete=models.SET_NULL,null=True, default='',blank=True)
    campus = models.ForeignKey(Campus,on_delete=models.SET_NULL,null=True, default='',blank=True)
    salary = models.IntegerField(default=0,blank=True)
    is_deleted = models.BooleanField(default=False)
    date_time_added = models.DateTimeField(auto_now_add=True,null=True, blank=True)

    class Meta:
        db_table = 'jobs'


class JobApplication(models.Model):
    id = models.CharField(
        primary_key=True,
        max_length=50,
        default=generate_custom_id,
        editable=False,
    )
    teacher = models.ForeignKey(Teacher,on_delete=models.SET_NULL,null=True, default='',blank=False)
    job = models.ForeignKey(Job,on_delete=models.SET_NULL,null=True, default='',blank=True)
    cover_letter = models.TextField(default='',max_length=1000,blank=True)
    is_accepted = models.BooleanField(default=False)
    is_rejected = models.BooleanField(default=False)
    is_withdrawn = models.BooleanField(default=False)
    is_deleted = models.BooleanField(default=False)
    date_time_added = models.DateTimeField(auto_now_add=True,null=True, blank=True)

    class Meta:
        db_table = 'job_applications'
        unique_together= ('job','teacher')
