from datetime import datetime
import math
import os
import string
from django.core.exceptions import ObjectDoesNotExist
from pyexpat import model
from random import random
from statistics import mode
from django.db import models
from tinymce.models import HTMLField
from PIL import Image
from io import BytesIO
from django.core.files import File
from django.contrib.auth.hashers import make_password
from apps.academy.models import Assignments, Campus, Class, Courses, DaysPerWeek, Levels, School, Sessions, Term
from apps.authentication.models import User
from django.utils.crypto import get_random_string

from apps.utils.uuid_generator import generate_custom_id



def upload_class_message_files(instance, filename):
    """ this function has to return the location to upload the file """
 
    return os.path.join('classroom\\attachments\\'+instance.school.name+ 
                        '\\'+instance.campus.name+ 
                        '\\' +str(instance.classroom_class.section.name) + '-' +str(instance.classroom_class.index) + '\\', filename)




class ClassRooms(models.Model):
    id = models.CharField(
        primary_key=True,
        max_length=50,
        default=generate_custom_id,
        editable=False,
    )
    
    
    school = models.ForeignKey(School, models.DO_NOTHING, default='', blank=True, null=True)
    classroom_class = models.ForeignKey(Class, models.DO_NOTHING, default='', blank=True, null=True)
    session = models.ForeignKey(Sessions, models.DO_NOTHING, default='', blank=True, null=True)
    days = models.ForeignKey(DaysPerWeek, models.DO_NOTHING, default='', blank=True, null=True)
    instructor = models.ForeignKey(User, models.SET_NULL, default='', blank=True, null=True,related_name="group_instructor")
    status = models.CharField(max_length=100, default='not started',blank=False,choices=(('not started','not started'),
                                                                                         ('in progress','in progress'),
                                                                                         ('completed','completed')))
    date_time_added = models.DateTimeField(auto_now_add=True,null=True, blank=True)
    link = models.TextField(default='',max_length=1000,blank=True)
    class Meta:
        
        db_table = 'classrooms'


    def __str__(self):
        try:
            return f"{self.course.name} {self.session.month} {self.session.start_date.year}"
        except Exception:
            return str(self.id)

    def save(self,*args,**kwargs):
        # try:
        #     self.payment_ref=self.payment.payment_ref
        # except Exception:
        #     pass

        super(ClassRooms,self).save()




class Messages(models.Model):
    id = models.CharField(
        primary_key=True,
        max_length=50,
        default=generate_custom_id,
        editable=False,
    )
    school = models.ForeignKey(School, models.DO_NOTHING, default='', blank=True, null=True)
    classroom_class = models.ForeignKey(Class, models.DO_NOTHING, default='', blank=True, null=True)
    campus = models.ForeignKey(Campus, models.DO_NOTHING, default='', blank=True, null=True)
    sender = models.ForeignKey(User, models.CASCADE, default='', blank=True, null=True)
    term = models.ForeignKey(Term, models.CASCADE, default=None, blank=True, null=True)
    classroom = models.ForeignKey(ClassRooms, models.DO_NOTHING, default=None, blank=True, null=True)
    text = models.TextField(max_length=2000, default='',blank=False,)
    file = models.FileField(default='',upload_to=upload_class_message_files,blank=True,null=True)
    is_sent = models.BooleanField(default=True)
    is_delivered = models.BooleanField(default=False)
    date_time_added = models.DateTimeField(auto_now_add=True,null=True, blank=True)

    class Meta:
        
        db_table = 'classroommessages'


    def __str__(self):
        try:
            return f"{self.user.first_name} {self.user.last_name} {self.message}"
        except Exception:
            return str(self.id)

    # def save(self,*args,**kwargs):

    #     super(Messages,self).save()






class ClassroomAssignments(models.Model):
    id = models.CharField(
        primary_key=True,
        max_length=50,
        default=generate_custom_id,
        editable=False,
    )
    classroom = models.ForeignKey(ClassRooms, models.DO_NOTHING,default='',blank=True,null=True)
    assignment = models.ForeignKey(Assignments, models.DO_NOTHING,default='',blank=True,null=True)

    class Meta:
        
        db_table = 'classroomassignments'



class AssignmentResponses(models.Model):
    id = models.CharField(
        primary_key=True,
        max_length=50,
        default=generate_custom_id,
        editable=False,
    )
    
    
    student = models.ForeignKey(User, models.DO_NOTHING,default='',blank=True,null=True)
    text = HTMLField(max_length=50, default='',)
    assignment = models.ForeignKey(ClassroomAssignments, models.DO_NOTHING,default='',blank=True,null=True)
    file = models.FileField(default='',blank=True,)
    url = models.TextField(default='',max_length=1000,blank=True)

    class Meta:
        
        db_table = 'assignmentresponses'
