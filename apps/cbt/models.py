from django.db import models
# from django.contrib.postgres.fields import ArrayField
# Create your models here.
# models.py
from apps.authentication.models import User

from apps.academy.models import (Topics,School,Campus,SchoolClass,Subject,
                                 Organization)


class Question(models.Model):
    title = models.CharField(max_length=100, null=True,blank=True)
    topic=models.ForeignKey(Topics,null=True,blank=True,on_delete=models.CASCADE)
    options=models.JSONField(null=True,blank=True,max_length=999999)
    answer=models.CharField(max_length=1000,null=True,blank=True)
    raw_response=models.JSONField(null=True,blank=True,max_length=999999)
    generated_by_ai=models.BooleanField(default=False)


    def __str__(self):
        return self.title




class Test(models.Model): #Please note that this models references both Test and Competition setup
    
    TERM_CHOICES = [
        ("first", "First Term"),
        ("second", "Second Term"),
        ("third", "Third Term"),
    ]

    TEST_TYPE_CHOICES = [
        ("test", "Test"),
        ("mid_term", "Mid Term"),
        ("final_exam", "Final Exam"),
    ]
    user = models.ForeignKey(User, on_delete=models.CASCADE, null=True, blank=True)
    subject = models.ForeignKey(Subject,on_delete=models.CASCADE, null=True,blank=True)
    school=models.ForeignKey(School,null=True,blank=True,on_delete=models.CASCADE)
    campus=models.ForeignKey(Campus,null=True,blank=True,on_delete=models.CASCADE)
    school_class = models.ForeignKey(SchoolClass,on_delete=models.CASCADE,null=True,blank=True)  # "Class" is reserved word in Python
    term = models.CharField(max_length=20, choices=TERM_CHOICES)
    test_type = models.CharField(max_length=20, choices=TEST_TYPE_CHOICES)
    duration=models.IntegerField(null=True,blank=True)
    questions = models.ManyToManyField(Question,blank=True)
    topics=models.ManyToManyField(Topics,blank=True)
    description = models.TextField(blank=True, null=True)
    raw_response=models.JSONField(null=True,blank=True,max_length=999999)
    no_of_options_per_questions=models.IntegerField(null=True,blank=True)
    no_of_questions=models.IntegerField(null=True,blank=True)

    organization=models.ForeignKey(Organization,blank=True,null=True,on_delete=models.CASCADE)
    max_age=models.IntegerField(null=True,blank=True)
    min_age=models.IntegerField(null=True,blank=True)
    competition_date=models.DateTimeField(null=True,blank=True)
    application_deadline=models.DateTimeField(null=True,blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.subject} - {self.test_type} ({self.term})"
