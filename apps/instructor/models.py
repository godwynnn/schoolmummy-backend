from django.db import models
from apps.academy.models import Campus, SchoolClass, School,Section, Subject
from apps.authentication.models import User
from apps.utils.uuid_generator import generate_custom_id

# Create your models here.



class Teacher(models.Model):
    id = models.CharField(
        primary_key=True,
        max_length=50,
        default=generate_custom_id,
        editable=False,
    )
    user = models.ForeignKey(User, models.CASCADE, default=None,)
    is_employed = models.BooleanField(default=False)
    date_time_added = models.DateTimeField(auto_now=True,null=True, blank=True)
    cv = models.FileField(default='',blank=True)
    intro_video = models.FileField(default='',blank=True)
    cover_photo = models.ImageField(blank=True)
    appraisal_video_link = models.TextField(default='',max_length=1000,blank=True)
    instagram_page = models.TextField(default='',max_length=1000,blank=True)
    facebook_page = models.TextField(default='',max_length=1000,blank=True)
    linkedin_page = models.TextField(default='',max_length=1000,blank=True)
    subjects = models.ManyToManyField(Subject,default='',blank=True)
    about = models.TextField(max_length=1000,default='',blank=True)
    username = models.CharField(max_length=100,default='',blank=True)
    is_deleted = models.BooleanField(default=False)
    class Meta:
        
        db_table = 'teachers'


    def __str__(self):
        try:
            return f"{self.user.first_name} {self.user.last_name}"
        except Exception:
            return str(self.id)

    # def save(self,*args,**kwargs):
    #     subjects = self.subjects
    #     self.subjects.set(subjects.all())
    #     super(Teacher,self).save()



class TeacherSchoolProfile(models.Model):
    id = models.CharField(
        primary_key=True,
        max_length=50,
        default=generate_custom_id,
        editable=False,
    )
    user = models.ForeignKey(User, models.CASCADE, default=None, blank=True, null=True)
    school = models.ForeignKey(School,models.SET_NULL,null=True, default='', blank=True,related_name='teacher_school_profiles')
    date_time_added = models.DateTimeField(auto_now=True,null=True, blank=True)
    is_admin = models.BooleanField(default=False)
    campuses = models.ManyToManyField(Campus,blank=True, default='')
    is_deleted = models.BooleanField(default=False)
    class Meta:
        
        db_table = 'teacher_school_profiles'


    def __str__(self):
        try:
            return f"{self.user.first_name} {self.school.name}"
        except Exception:
            return str(self.id)

    # def save(self,*args,**kwargs):
    #     try:
    #         self.payment_ref=self.payment.payment_ref
    #     except Exception:
    #         pass

    #     super(Applications,self).save()
    def delete(self,*args,**kwargs):
        self.is_deleted = True
        super(TeacherSchoolProfile,self).save()



class TeacherCampusProfile(models.Model):
    id = models.CharField(
        primary_key=True,
        max_length=50,
        default=generate_custom_id,
        editable=False,
    )    
    user = models.ForeignKey(User, models.CASCADE, default=None, blank=True, null=True)
    school = models.ForeignKey(School,models.SET_NULL,null=True, default='', blank=True, related_name='teacher_campus_profiles')
    date_time_added = models.DateTimeField(auto_now=True,null=True, blank=True)
    section = models.ForeignKey(Section, on_delete=models.SET_NULL,null=True, default=None)
    campus = models.ForeignKey(Campus,models.CASCADE,null=True, blank=True, default=None)
    is_admin = models.BooleanField(default=False)
    is_deleted = models.BooleanField(default=False)

    class Meta:
        
        db_table = 'teacher_campus_profile'


    def __str__(self):
        try:
            return f"{self.user.first_name} {self.campus.name}"
        except Exception:
            return str(self.id)

    # def save(self,*args,**kwargs):
    #     try:
    #         self.payment_ref=self.payment.payment_ref
    #     except Exception:
    #         pass

    #     super(Applications,self).save()
    def delete(self,*args,**kwargs):
        self.is_deleted = True
        super(TeacherCampusProfile,self).save()


class TeacherClassProfile(models.Model):
    id = models.CharField(
        primary_key=True,
        max_length=50,
        default=generate_custom_id,
        editable=False,
    )
    
    
    user = models.ForeignKey(User, models.CASCADE, default=None, blank=True, null=True)
    school = models.ForeignKey(School,models.SET_NULL,null=True, default='', blank=True,)
    date_time_added = models.DateTimeField(auto_now=True,null=True, blank=True)
    campus = models.ForeignKey(Campus,models.SET_NULL,null=True, blank=True, default='')
    subjects = models.ManyToManyField(Subject, default='',blank=True)
    campus_class = models.ForeignKey(SchoolClass,models.SET_NULL,null=True, default='',blank=True)
    is_deleted = models.BooleanField(default=False)

    class Meta:
        
        db_table = 'teacher_class_profile'


    def __str__(self):
        try:
            return f"{self.user.first_name} {self.school.name}"
        except Exception:
            return str(self.id)

    # def save(self,*args,**kwargs):
    #     try:
    #         self.payment_ref=self.payment.payment_ref
    #     except Exception:
    #         pass

    #     super(Applications,self).save()
    def delete(self,*args,**kwargs):
        self.is_deleted = True
        super(TeacherClassProfile,self).save()



class JoinRequest(models.Model):
    id = models.CharField(
        primary_key=True,
        max_length=50,
        default=generate_custom_id,
        editable=False,
    )
    
    user=models.ForeignKey(User,on_delete=models.CASCADE,null=True,blank=False)
    school=models.ForeignKey(School,on_delete=models.CASCADE,null=True,blank=False)
    date_time_added = models.DateTimeField(auto_now=True)
    is_accepted = models.BooleanField(default=False)
    is_rejected = models.BooleanField(default=False)
    is_deleted = models.BooleanField(default=False)

    class Meta:
        
        db_table = 'joinrequests'


    def __str__(self):
        return self.user.get_full_name() + ' '+ str(self.school.name)

    # def save(self,*args,**kwargs):
    #     if self.name == 'Premium':
    #         self.price=5000
    #     super(JoinRequest,self).save()

    # def delete(self,*args,**kwargs):
    #     self.is_deleted = True
    #     super(JoinRequest,self).save()