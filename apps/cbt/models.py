from django.db import models
# from django.contrib.postgres.fields import ArrayField
# Create your models here.
# models.py
from apps.authentication.models import User
from django.utils import timezone
from apps.academy.models import (Topics,School,Campus,SchoolClass,Subject,
                                 Organization)
import datetime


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
    # test_type = models.ForeignKey(max_length=20, choices=TEST_TYPE_CHOICES)
    minute=models.IntegerField(null=True,blank=True)
    hour=models.IntegerField(null=True,blank=True)
    questions = models.ManyToManyField(Question,blank=True)
    topics=models.ManyToManyField(Topics,blank=True)
    description = models.TextField(blank=True, null=True)
    raw_response=models.JSONField(null=True,blank=True,max_length=999999)
    no_of_options_per_questions=models.IntegerField(null=True,blank=True)
    no_of_questions=models.IntegerField(null=True,blank=True)

    organization=models.ForeignKey(Organization,blank=True,null=True,on_delete=models.CASCADE)
    applicants=models.ManyToManyField(User,related_name='applicants')
    max_age=models.IntegerField(null=True,blank=True)
    min_age=models.IntegerField(null=True,blank=True)
    competition_date=models.DateTimeField(null=True,blank=True)
    application_deadline=models.DateTimeField(null=True,blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.subject} - {self.test_type} ({self.term})"


class Submission(models.Model):
    """Stores each user's response to a test."""
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='submissions')
    test = models.ForeignKey(Test, on_delete=models.CASCADE, related_name='submissions')

    # Store answers as JSON (e.g., {"Q1": "A", "Q2": "C"})
    response = models.JSONField(default=dict, blank=True)

    date_time_started = models.DateTimeField(auto_now_add=True)
    date_time_submitted = models.DateTimeField(null=True, blank=True)

    is_auto_submitted = models.BooleanField(default=False)
    is_user_submitted = models.BooleanField(default=False)

    # Time used in seconds
    time_used = models.PositiveIntegerField(default=0)

    # Track user's last interaction
    last_activity_time = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ['-date_time_started']

    def __str__(self):
        return f"{self.user.username} - {self.test.title}"

    def mark_submitted(self, auto=False):
        """Mark submission as completed."""
        
            
        
        self.date_time_submitted = timezone.now()
        self.is_auto_submitted = auto
        self.is_user_submitted = not auto
        self.save(update_fields=['date_time_submitted', 'is_auto_submitted', 'is_user_submitted'])
