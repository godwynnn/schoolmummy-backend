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
from apps.academy.models import  Campus, Class, Courses, DaysPerWeek, Levels, School, Sessions, Subject, Term
from apps.authentication.models import User
from django.utils.crypto import get_random_string

from apps.instructor.models import Teacher
from apps.student.models import Student
from apps.utils.uuid_generator import generate_custom_id



def upload_class_message_files(instance, filename):
    """ this function has to return the location to upload the file """
 
    return os.path.join('classroom\\attachments\\'+instance.school.name+ 
                        '\\'+instance.campus.name+ 
                        '\\' +str(instance.classroom_class.section.name) + '-' +str(instance.classroom_class.index) + '\\', filename)




class Classroom(models.Model):
    id = models.CharField(
        primary_key=True,
        max_length=50,
        default=generate_custom_id,
        editable=False,
    )
    name = models.CharField(max_length=100, default='',blank=False)
    school = models.ForeignKey(School, models.DO_NOTHING, default=None, blank=True, null=True)
    campus = models.ForeignKey(Campus, models.DO_NOTHING, default=None, blank=True, null=True)
    classroom_class = models.ForeignKey(Class, models.DO_NOTHING, default=None, blank=True, null=True,related_name='classroom_class')
    session = models.ForeignKey(Sessions, models.DO_NOTHING, default=None, blank=True, null=True)
    term = models.ForeignKey(Term, models.DO_NOTHING, default=None, blank=True, null=True)
    user = models.ForeignKey(User, models.SET_NULL, default=None,null=True)
    participants = models.ManyToManyField(User, default=None, blank=True,related_name='participants')
    date_time_added = models.DateTimeField(auto_now_add=True,null=True, blank=True)
    link = models.TextField(default='',max_length=1000,blank=True)
    is_deleted = models.BooleanField(default=False)


    class Meta:
        
        db_table = 'classrooms'


    def __str__(self):
        try:
            return f"{self.session.month} {self.session.start_date.year}"
        except Exception:
            return str(self.id)

    def save(self,*args,**kwargs):
        # try:
        #     self.payment_ref=self.payment.payment_ref
        # except Exception:
        #     pass

        super(Classroom,self).save()


    def delete(self,*args,**kwargs):
        self.is_deleted = True
        super(Classroom,self).save()



class Messages(models.Model):
    id = models.CharField(
        primary_key=True,
        max_length=50,
        default=generate_custom_id,
        editable=False,
    )
    school = models.ForeignKey(School, models.DO_NOTHING, default=None, blank=True, null=True)
    classroom_class = models.ForeignKey(Class, models.DO_NOTHING, default=None, blank=True, null=True)
    campus = models.ForeignKey(Campus, models.DO_NOTHING, default=None, blank=True, null=True)
    sender = models.ForeignKey(User, models.CASCADE, default=None, blank=True, null=True)
    term = models.ForeignKey(Term, models.CASCADE, default=None, blank=True, null=True)
    classroom = models.ForeignKey(Classroom, models.DO_NOTHING, default=None, blank=True, null=True)
    text = models.TextField(max_length=2000, default=None,blank=False,)
    file = models.FileField(default=None,upload_to=upload_class_message_files,blank=True,null=True)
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



class Assignment(models.Model):
    id = models.CharField(
        primary_key=True,
        max_length=50,
        default=generate_custom_id,
        editable=False,
    )
    classroom_class = models.ForeignKey(
        Class, on_delete=models.CASCADE, related_name="assignments"
    )
    classroom = models.ForeignKey(
        Classroom, on_delete=models.CASCADE, null=True, default=None
    )
    title = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    week = models.PositiveIntegerField(blank=True, null=True)
    due_date = models.DateTimeField()
    date_time_added = models.DateTimeField(auto_now_add=True)
    teacher = models.ForeignKey(Teacher, models.CASCADE, default=None, blank=True, null=True)
    school = models.ForeignKey(School,models.SET_NULL,null=True, default=None, blank=True,)
    campus = models.ForeignKey(Campus,models.SET_NULL,null=True, blank=True, default=None)
    subject = models.ForeignKey(Subject,models.SET_NULL,null=True, blank=True, default=None)
    term = models.ForeignKey(Term,models.SET_NULL,null=True, blank=True, default=None)
    attachment = models.FileField(default=None,upload_to=upload_class_message_files,blank=True,null=True)
    
    def __str__(self):
        return f"{self.title} (Week {self.week})"


class AssignmentSubmission(models.Model):
    id = models.CharField(
        primary_key=True,
        max_length=50,
        default=generate_custom_id,
        editable=False,
    )
    assignment = models.ForeignKey(
        Assignment, on_delete=models.CASCADE, related_name="submissions"
    )
    student = models.ForeignKey(
        Student, on_delete=models.CASCADE, default=None, null=True, related_name="assignment_submissions"
    )
    attempt_number = models.PositiveIntegerField(default=1)
    text = models.TextField(blank=True)
    attachment = models.FileField(upload_to=upload_class_message_files, blank=True, null=True)
    date_time_added = models.DateTimeField(auto_now_add=True)
    classroom_class = models.ForeignKey(
        Class, on_delete=models.CASCADE, related_name="classroom", default=None, null=True,
    )
    school = models.ForeignKey(School,models.SET_NULL,null=True, default='', blank=True,)
    campus = models.ForeignKey(Campus,models.SET_NULL,null=True, blank=True, default='')
    # grading
    score = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    feedback = models.TextField(blank=True)
    graded_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="graded_submissions",
    )
    graded_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["student", "attempt_number"]

    def save(self, *args, **kwargs):
        # auto-increment attempt number
        if not self.pk:
            last = AssignmentSubmission.objects.filter(
                assignment=self.assignment, student=self.student
            ).order_by("-attempt_number").first()
            if last:
                self.attempt_number = last.attempt_number + 1
            else:
                self.attempt_number = 1
        super().save(*args, **kwargs)

    def is_latest(self):
        latest = AssignmentSubmission.objects.filter(
            assignment=self.assignment, student=self.student
        ).order_by("-attempt_number").first()
        return latest and latest.id == self.id



class ParticipantInvite(models.Model):
    id = models.CharField(
        primary_key=True,
        max_length=50,
        default=generate_custom_id,
        editable=False,
    )
    
    # user=models.ForeignKey(User,on_delete=models.CASCADE,null=True,blank=False)
    email = models.EmailField(max_length=254, default='', blank=False)
    classroom=models.ForeignKey(Classroom,on_delete=models.CASCADE,null=True,blank=False)
    date_time_added = models.DateTimeField(auto_now_add=True)
    is_accepted = models.BooleanField(default=False)
    is_rejected = models.BooleanField(default=False)
    is_deleted = models.BooleanField(default=False)
    invited_by = models.ForeignKey(User,on_delete=models.CASCADE,null=True,blank=False,related_name='participant_invited_by')
    class Meta:
        
        db_table = 'participantinvites'


    def __str__(self):
        return self.email + ' '+ str(self.classrom.name)

    # def save(self,*args,**kwargs):
    #     if self.name == 'Premium':
    #         self.price=5000
    #     super(JoinRequest,self).save()

    def delete(self,*args,**kwargs):
        self.is_deleted = True
        super(ParticipantInvite,self).save()