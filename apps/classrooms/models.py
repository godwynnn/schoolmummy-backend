import os
from django.db import models
from apps.academy.models import  AcademicCycle, Campus, Lesson, Module, SchoolClass, School, Session, Subject, Topics
from apps.authentication.models import User
from apps.utils.uuid_generator import generate_custom_id
from django.utils import timezone

def upload_class_message_files(instance, filename):
    """ this function has to return the location to upload the file """
 
    return os.path.join('classroom\\attachments\\'+str(timezone.now().date())+'\\', filename)


def upload_school_assignment_files(instance, filename):
    """ this function has to return the location to upload the file """
    folder_name = ''
 
    return os.path.join('school\\attachments\\'+str(timezone.now().date())+'\\', filename)

def upload_classroom_files(instance, filename):
    """ this function has to return the location to upload the file """
 
    return os.path.join('classroom\\attachments\\'+str(timezone.now().date())+'\\', filename)




class Classroom(models.Model):
    id = models.CharField(
        primary_key=True,
        max_length=50,
        default=generate_custom_id,
        editable=False,
    )
    name = models.CharField(max_length=100, default='',blank=True)
    school = models.ForeignKey(School, models.CASCADE, default=None, blank=True, null=True)
    campus = models.ForeignKey(Campus, models.CASCADE, default=None, blank=True, null=True)
    school_class = models.ForeignKey(SchoolClass, models.CASCADE, default=None, blank=True, null=True,related_name='school_class')
    session = models.ForeignKey(Session, models.SET_NULL, default=None, blank=True, null=True)
    academic_cycle = models.ForeignKey(AcademicCycle, models.SET_NULL, default=None, blank=True, null=True)
    user = models.ForeignKey(User, models.CASCADE, default=None,null=True)
    participants = models.ManyToManyField(User, default=None, blank=True,related_name='participants')
    admins = models.ManyToManyField(User, default=None, blank=True,related_name='classrooms')
    date_time_added = models.DateTimeField(auto_now=True,null=True, blank=True)
    link = models.TextField(default=None,max_length=1000,blank=True, null=True)
    is_deleted = models.BooleanField(default=False)
    topics = models.ManyToManyField(Topics, default=None,blank=True)
    lessons = models.ManyToManyField(Lesson, default=None, blank=True, related_name='classrooms')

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
    school = models.ForeignKey(School, models.CASCADE, default=None, blank=True, null=True)
    school_class = models.ForeignKey(SchoolClass, models.CASCADE, default=None, blank=True, null=True, related_name='messages')
    campus = models.ForeignKey(Campus, models.SET_NULL, default=None, blank=True, null=True)
    sender = models.ForeignKey(User, models.CASCADE, default=None, blank=True, null=True, related_name='messages')
    academic_cycle = models.ForeignKey(AcademicCycle, models.SET_NULL, default=None, blank=True, null=True)
    classroom = models.ForeignKey(Classroom, models.SET_NULL, default=None, blank=True, null=True)
    text = models.TextField(max_length=2000, default=None,blank=False,)
    file = models.FileField(default=None,upload_to=upload_classroom_files,blank=True,null=True)
    is_sent = models.BooleanField(default=True)
    is_delivered = models.BooleanField(default=False)
    is_deleted = models.BooleanField(default=False)
    date_time_added = models.DateTimeField(auto_now=True,null=True, blank=True)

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
    school_class = models.ForeignKey(
        SchoolClass, on_delete=models.CASCADE, null=True,default=None, related_name="assignments"
    )
    classroom = models.ForeignKey(
        Classroom, on_delete=models.CASCADE, null=True, default=None
    )
    title = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    week = models.PositiveIntegerField(blank=True, null=True)
    due_date = models.DateTimeField()
    date_time_added = models.DateTimeField(auto_now=True)
    user = models.ForeignKey(User, models.CASCADE, default=None, blank=True, null=True)
    school = models.ForeignKey(School,models.CASCADE,null=True, default=None, blank=True,)
    campus = models.ForeignKey(Campus,models.SET_NULL,null=True, blank=True, default=None)
    subject = models.ForeignKey(Subject,models.SET_NULL,null=True, blank=True, default=None)
    academic_cycle = models.ForeignKey(AcademicCycle, models.SET_NULL, default=None, blank=True, null=True)
    attachment = models.FileField(default=None,upload_to=upload_classroom_files,blank=True,null=True)
    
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
    user = models.ForeignKey(
        User, on_delete=models.CASCADE, default=None, null=True, related_name="assignment_submissions"
    )
    attempt_number = models.PositiveIntegerField(default=1)
    text = models.TextField(blank=True)
    attachment = models.FileField(upload_to=upload_school_assignment_files, blank=True, null=True)
    date_time_added = models.DateTimeField(auto_now=True)
    school_class = models.ForeignKey(
        SchoolClass, on_delete=models.CASCADE, related_name="school_assignment_submissions", default=None, null=True,
    )
    classroom = models.ForeignKey(
        Classroom, on_delete=models.CASCADE, related_name="classroom", default=None, null=True,
    )
    school = models.ForeignKey(School,models.CASCADE,null=True, default=None, blank=True,)
    campus = models.ForeignKey(Campus,models.SET_NULL,null=True, blank=True, default=None)
    # grading
    score = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    feedback = models.TextField(blank=True)
    is_graded = models.BooleanField(default = False)
    graded_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="graded_submissions",
    )
    graded_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["user", "attempt_number"]

    def save(self, *args, **kwargs):
        # auto-increment attempt number
        if not self.pk:
            last = AssignmentSubmission.objects.filter(
                assignment=self.assignment, user=self.user
            ).order_by("-attempt_number").first()
            if last:
                self.attempt_number = last.attempt_number + 1
            else:
                self.attempt_number = 1
        super().save(*args, **kwargs)

    def is_latest(self):
        latest = AssignmentSubmission.objects.filter(
            assignment=self.assignment, user=self.user
        ).order_by("-attempt_number").first()
        return latest and latest.id == self.id
    

class StudentClassroomProfile(models.Model):
    id = models.CharField(
        primary_key=True,
        max_length=50,
        default=generate_custom_id,
        editable=False,
    )
    user = models.ForeignKey(
        User, on_delete=models.CASCADE, default=None, null=True, related_name="clasroom_profiles"
    )
    created_at = models.DateTimeField(auto_now=True)
    classroom = models.ForeignKey(
        Classroom, on_delete=models.CASCADE, related_name="profiles", default=None, null=True,
    )
    feedback = models.TextField(blank=True)
    modules_completed = models.ManyToManyField(Module, default=None, blank=True)
    score = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    percentage_progress = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["score"]

    # def save(self, *args, **kwargs):
    #     # auto-increment attempt number
    #     if not self.pk:
    #         last = AssignmentSubmission.objects.filter(
    #             assignment=self.assignment, user=self.user
    #         ).order_by("-attempt_number").first()
    #         if last:
    #             self.attempt_number = last.attempt_number + 1
    #         else:
    #             self.attempt_number = 1
    #     super().save(*args, **kwargs)

    # def is_latest(self):
    #     latest = AssignmentSubmission.objects.filter(
    #         assignment=self.assignment, user=self.user
    #     ).order_by("-attempt_number").first()
    #     return latest and latest.id == self.id



class ParticipantInvite(models.Model):
    id = models.CharField(
        primary_key=True,
        max_length=50,
        default=generate_custom_id,
        editable=False,
    )
    
    # user=models.ForeignKey(User,on_delete=models.CASCADE,null=True,blank=False)
    email = models.EmailField(max_length=254, default=None, blank=False)
    classroom=models.ForeignKey(Classroom,on_delete=models.CASCADE,null=True,blank=True, default=None)
    date_time_added = models.DateTimeField(auto_now=True)
    is_accepted = models.BooleanField(default=False)
    is_rejected = models.BooleanField(default=False)
    is_deleted = models.BooleanField(default=False)
    invited_by = models.ForeignKey(User,on_delete=models.CASCADE,null=True,blank=True, default=None,related_name='participant_invited_by')
    class Meta:
        
        db_table = 'participantinvites'


    def __str__(self):
        return self.email + ' '+ str(self.classroom.name)

    # def save(self,*args,**kwargs):
    #     if self.name == 'Standard':
    #         self.price=5000
    #     super(JoinRequest,self).save()

    def delete(self,*args,**kwargs):
        self.is_deleted = True
        super(ParticipantInvite,self).save()
