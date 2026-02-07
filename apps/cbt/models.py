from django.db import models
# from django.contrib.postgres.fields import ArrayField
# Create your models here.
# models.py
from apps.authentication.models import User
from django.utils import timezone
from apps.academy.models import (Topics,School,Campus,SchoolClass,Subject,
                                 Organization,TestType,AcademicCycle)
from apps.classrooms.models import Classroom
from apps.utils.uuid_generator import generate_custom_id

class Question(models.Model):
    id = models.CharField(
        primary_key=True,
        max_length=50,
        default=generate_custom_id,
        editable=False,
    )
    title = models.CharField(max_length=5000, null=True,blank=True)
    topic=models.ForeignKey(Topics,null=True,blank=True,on_delete=models.CASCADE)
    options=models.JSONField(null=True,blank=True,max_length=999999)
    answer=models.CharField(max_length=1000,null=True,blank=True)
    explanation=models.CharField(max_length=5000,null=True,blank=True)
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
    id = models.CharField(
        primary_key=True,
        max_length=50,
        default=generate_custom_id,
        editable=False,
    )
    title=models.CharField(max_length=5000,null=True,blank=True)
    subject = models.ForeignKey(Subject,on_delete=models.CASCADE, null=True,blank=True)
    school=models.ForeignKey(School,null=True,blank=True,on_delete=models.CASCADE)
    campus=models.ForeignKey(Campus,null=True,blank=True,on_delete=models.CASCADE)
    school_class = models.ForeignKey(SchoolClass,on_delete=models.CASCADE,null=True,blank=True)  # "Class" is reserved word in Python
    classroom = models.ForeignKey(Classroom,on_delete=models.CASCADE,null=True,blank=True)  # "Class"
    academic_cycle = models.ForeignKey(AcademicCycle, null=True,blank=True,on_delete=models.CASCADE)
    test_type = models.ForeignKey(TestType, null=True,blank=True,on_delete=models.CASCADE)
    duration=models.IntegerField(null=True,blank=True,default=0)
    # hour=models.IntegerField(null=True,blank=True)
    questions = models.ManyToManyField(Question,blank=True)
    topics=models.ManyToManyField(Topics,blank=True)
    description = models.TextField(blank=True, null=True)
    instruction = models.TextField(blank=True, null=True)
    raw_response=models.JSONField(null=True,blank=True,max_length=999999)
    no_of_options_per_questions=models.IntegerField(null=True,blank=True)
    no_of_questions=models.IntegerField(null=True,blank=True)
    score=models.IntegerField(default=0,null=True,blank=True)

    organization=models.ForeignKey(Organization,blank=True,null=True,on_delete=models.CASCADE)
    participants=models.ManyToManyField(User,related_name='applicants')
    invites_only=models.BooleanField(default=False)
    email_address=models.JSONField(blank=True,null=True)
    max_age=models.IntegerField(null=True,blank=True)
    min_age=models.IntegerField(null=True,blank=True)
    competition_date=models.DateTimeField(null=True,blank=True)
    application_deadline=models.DateTimeField(null=True,blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.subject} - {self.user.email}"


class Submission(models.Model):
    """Stores each user's response to a test."""
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='submissions',blank=True,null=True)
    test = models.ForeignKey(Test, on_delete=models.CASCADE, related_name='submissions_test',blank=True,null=True)
    countdown=models.IntegerField(null=True,blank=True)
    # Store answers as JSON (e.g., {"Q1": "A", "Q2": "C"})
    response = models.JSONField(default=dict, blank=True)
    score=models.IntegerField(null=True,blank=True)
    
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

    # def __str__(self):
    #     return f"{self.user.username} - {self.test.subject}"

    def mark_submitted(self, auto=False):
        """Mark submission as completed."""
        
            
        
        self.date_time_submitted = timezone.now()
        self.is_auto_submitted = auto
        self.is_user_submitted = not auto
        self.save(update_fields=['date_time_submitted', 'is_auto_submitted', 'is_user_submitted'])




class MockTest(models.Model):
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="mock_tests"
    )
    id = models.CharField(
        primary_key=True,
        max_length=50,
        default=generate_custom_id,
        editable=False,
    )
    title=models.CharField(max_length=5000,null=True,blank=True)
    prompt=models.CharField(max_length=5000,null=True,blank=True)

    duration = models.PositiveIntegerField(
        help_text="Duration in minutes"
    )
    questions = models.JSONField(
        help_text="List or structure of questions"
    )
    score = models.IntegerField(
        null=True,
        blank=True,
        help_text="Final score of the mock test"
    )
    is_submitted=models.BooleanField(default=False)
    date_created = models.DateTimeField(
        auto_now_add=True
    )
    generated_by_ai=models.BooleanField(default=True)


    def __str__(self):
        return f"MockTest #{self.id} - {self.user}"
    
    

class Revision(models.Model):
    id = models.CharField(
        primary_key=True,
        max_length=50,
        default=generate_custom_id,
        editable=False
    )

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="revisions"
    )

    title = models.CharField(max_length=150)

    prompt = models.TextField(
        help_text="Question or prompt submitted by the student"
    )

    answer = models.TextField(
        help_text="AI or teacher-generated revision response",
        null=True,blank=True
        
    )
    response=models.JSONField(default=dict,null=True,blank=True)
    introduction=models.CharField(max_length=500,null=True,blank=True)
    image=models.URLField(null=True,blank=True)

    date_time_created = models.DateTimeField(default=timezone.now)
    date_time_updated = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.title} - {self.user}"