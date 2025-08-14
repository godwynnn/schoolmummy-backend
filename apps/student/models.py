from datetime import datetime
import random
from django.core.exceptions import ObjectDoesNotExist
from django.db import models
from tinymce.models import HTMLField
from apps.academy.models import Courses, DaysPerWeek, Levels, School, Sessions, Class, Subject,Term,Campus
from apps.authentication.models import Profile, User
from apps.classrooms.models import ClassRooms
from apps.pay.models import Payments
from apps.utils.files import upload_student_files
from apps.utils.uuid_generator import generate_custom_id



class Student(models.Model):
    id = models.CharField(
        primary_key=True,
        max_length=50,
        default=generate_custom_id,
        editable=False,
    )
    user= models.OneToOneField(User,on_delete=models.CASCADE, default='')
    campus = models.ForeignKey(Campus,on_delete=models.SET_NULL,null=True, default='',)
    current_class = models.ForeignKey(Class,on_delete=models.SET_NULL,null=True, default='',)
    date_admitted= models.DateField(auto_now_add=True,null=True)
    passport_photograph= models.FileField(default='',blank=True,upload_to= upload_student_files)
    last_report_card = models.FileField( default='',blank=True,upload_to= upload_student_files,)
    sidn = models.CharField(default='',max_length=200,blank=True)
    created_by= models.ForeignKey(User,on_delete=models.SET_NULL,null=True, default='',related_name='created_by')
    password = models.CharField(max_length=100, default='')
    mode = models.CharField(max_length=100, default='')
    is_deleted = models.BooleanField(default=False)
    is_admin_created = models.BooleanField(default=False)
    is_parent_created = models.BooleanField(default=False)
    def __str__(self) -> str:
        try:
            return self.user.get_full_name()
        except Exception:
            return self.sidn


    def save(self,*args,**kwargs):
        if not self.sidn:
            school_initials = ''
            if self.campus:
                school_name_words = self.campus.school.name.strip().split(' ')
                for word in school_name_words:
                    school_initials+=word[0]
                while True:
                    sidn =  f'{school_initials}/{self.current_class.index}/{str(round(random.random() * 9999999999999999))[:5]}/{datetime.now().year}'
                    try:
                        Student.objects.get(sidn = sidn )
                    except ObjectDoesNotExist:
                        self.sidn = sidn
                        break
            else:
                student_name_words_initials= ''
                student_name_words = self.user.get_full_name().strip().split(' ')
                for word in student_name_words:
                    student_name_words_initials+=word[0]
                while True:
                    sidn =  f'{student_name_words_initials}/{str(round(random.random() * 9999999999999999))[:5]}/{datetime.now().year}'
                    try:
                        Student.objects.get(sidn = sidn )
                    except ObjectDoesNotExist:
                        self.sidn = sidn
                        break
        if not self.password:
            self.password = str(round(random.random() * 9999999999999999))[:10]

        super(Student,self).save()

    def delete(self,*args,**kwargs):
        self.is_deleted = True
        super(Student,self).save()



class StudentSchoolProfile(models.Model):
    id = models.CharField(
        primary_key=True,
        max_length=50,
        default=generate_custom_id,
        editable=False,
    )
    student = models.ForeignKey(Student, models.CASCADE, default='', blank=True, null=True)
    school = models.ForeignKey(School,models.SET_NULL,null=True, default='', blank=True,)
    date_time_added = models.DateTimeField(auto_now_add=True,null=True, blank=True)
    campus = models.ForeignKey(Campus,on_delete=models.CASCADE,  blank=True, default=None)
    current_class = models.ForeignKey(Class,on_delete=models.SET_NULL,null=True, default=None,)
    is_deleted = models.BooleanField(default=False)
    class Meta:
        
        db_table = 'student_school_profiles'


    def __str__(self):
        try:
            return f"{self.student.user.first_name} {self.school.name}"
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
        super(StudentSchoolProfile,self).save()



class Applications(models.Model):
    id = models.CharField(
        primary_key=True,
        max_length=50,
        default=generate_custom_id,
        editable=False,
    )
    user = models.ForeignKey(User, models.CASCADE, default='', blank=True, null=True)
    class_applied_for = models.ForeignKey(Class, models.CASCADE, default='', blank=True, null=True,)
    course = models.ForeignKey(Courses, models.DO_NOTHING, default='', blank=True, null=True)
    level = models.ForeignKey(Levels, models.CASCADE, default='', blank=True, null=True)
    learning_mode = models.CharField(max_length=100, default='',blank=False,choices=(('hybrid','hybrid'),('solo','solo')))
    days = models.ForeignKey(DaysPerWeek, models.DO_NOTHING, default='', blank=True, null=True)
    session = models.ForeignKey(Sessions, models.DO_NOTHING, default='', blank=True, null=True)
    payment = models.ForeignKey(Payments,null=True,on_delete=models.SET_NULL,  default='', blank=True,max_length=200 )
    status = models.CharField(max_length=100, default='awaiting payment',blank=False,choices=(('not started','not started'),
                                                                                         ('in progress','in progress'),
                                                                                         ('completed','completed'),
                                                                                         ('awaiting payment','awaiting payment')))
    admission_status = models.CharField(max_length=200,default='pending')
    date_time_added = models.DateTimeField(auto_now_add=True,null=True, blank=True)
    referred_by_user = models.ForeignKey(User, models.CASCADE, default='', blank=True, null=True,related_name='user')
    referred_by_text = models.CharField(max_length=200,default='',blank=True)
    passport_photograph= models.FileField(default='',blank=True,upload_to= upload_student_files)
    last_report_card = models.FileField( default='',blank=True,upload_to= upload_student_files,)
    is_submitted = models.BooleanField(default=False)
    is_admitted = models.BooleanField(default=False)
    is_rejected = models.BooleanField(default=False)
    campus = models.ForeignKey(Campus,on_delete=models.SET_NULL,null=True,blank=True)


    class Meta:
        
        db_table = 'applications'


    def __str__(self):
        try:
            return f"{self.user.first_name} {self.user.last_name}"
        except Exception:
            return str(self.id)

    def create_student(self):
        try:
            Student.objects.get(user=self.user)
        except ObjectDoesNotExist:
            student = Student.objects.create(user=self.user,campus=self.campus,current_class =self.class_applied_for,
                                             passport_photograph=self.passport_photograph,last_report_card = self.last_report_card,
                                             sidn = f'AA/{self.class_applied_for.index}/00{Student.objects.all().count()+1}/{datetime.now().year}')
            student.user.avatar= self.passport_photograph
            student.user.save()
            student.save()
        try:
            profile = Profile.objects.get(user=self.user)
            profile.campus= self.campus
            profile.is_student = True
        except ObjectDoesNotExist:
            profile = Profile.objects.get_or_create(user=self.user,campus=self.campus,is_student=True)

    def save(self,*args,**kwargs):
        if self.is_admitted:
            self.admission_status = "admitted"
            self.create_student()
        super(Applications,self).save()




class StudentCourses(models.Model):
    id = models.CharField(
        primary_key=True,
        max_length=50,
        default=generate_custom_id,
        editable=False,
    )
    course = models.ForeignKey(Courses, models.DO_NOTHING, default='', blank=True, null=True)
    user = models.ForeignKey(User, models.DO_NOTHING, default='', blank=True, null=True)
    classroom = models.ForeignKey(ClassRooms, models.DO_NOTHING, default='', blank=True, null=True)
    level = models.ForeignKey(Levels, models.DO_NOTHING, default='', blank=True, null=True)
    session = models.ForeignKey(Sessions, models.DO_NOTHING, default='', blank=True, null=True)
    days = models.ForeignKey(DaysPerWeek, models.DO_NOTHING, default='', blank=True, null=True)
    status = models.CharField(max_length=100, default='not started',blank=False,choices=(('not started','not started'),
                                                                                         ('in progress','in progress'),
                                                                                         ('completed','completed')))
    date_time_added = models.DateTimeField(auto_now_add=True,null=True, blank=True)
    payment = models.ForeignKey(Payments,null=True,on_delete=models.SET_NULL,  default='', blank=True,max_length=200 )
    payment_ref = models.CharField(max_length=100, default='',blank=False,)
    class Meta:
        
        db_table = 'studentcourses'


    def __str__(self):
        try:
            return f"{self.course.name} {self.session.month} {self.session.start_date.year}"
        except Exception:
            return str(self.id)

    def save(self,*args,**kwargs):
        try:
            self.payment_ref=self.payment.reference
        except Exception:
            pass
        super(StudentCourses,self).save()


class Score(models.Model):
    id = models.CharField(
        primary_key=True,
        max_length=50,
        default=generate_custom_id,
        editable=False,
    )
    student_school_profile = models.ForeignKey(StudentSchoolProfile,on_delete=models.CASCADE,null=True)
    subject = models.ForeignKey(Subject,on_delete=models.SET_NULL,null=True, default=None)
    ca = models.IntegerField(default=0)
    test = models.IntegerField(default=0)
    mid_term_project = models.IntegerField(default=0)
    mid_term_exam = models.IntegerField(default=0)
    final_exam = models.IntegerField(default=0)
    total = models.IntegerField(default=0)
    grade = models.CharField(default='',blank=True,max_length=10)
    comment= models.CharField(default='',max_length=200,blank=True)
    term = models.ForeignKey(Term,on_delete=models.CASCADE, default=None)
    student_class = models.ForeignKey(Class,on_delete=models.SET_NULL,null=True,default=None)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['student_school_profile','subject','term'],name='unique_score')
        ]


    def set_grade(self):
        total = self.total
        if total > 85:
            if total > 89:
                self.grade = 'A1'
            else:
                self.grade = 'A2'
        elif total > 70:
            if total > 77:
                self.grade = 'B3'
            else:
                self.grade = 'B4'
        elif total > 55:
            if total > 62:
                self.grade = 'C5'
            else:
                self.grade = 'C6'
        elif total > 39:
            if total > 47:
                self.grade = 'D7'
            else:
                self.grade = 'D8'
        else:
            self.grade = 'F'

    def save(self,*args,**kwargs):
        self.total = self.ca + self.test +self.mid_term_exam +self.mid_term_project +self.final_exam
        self.set_grade()
        super(Score,self).save()



    def __str__(self):
        try:
            return f"{self.student.user.first_name} {self.subject.name} {self.total}"
        except Exception:
            return str(self.id)


class ReportPin(models.Model):
    
    id = models.CharField(
        primary_key=True,
        max_length=50,
        default=generate_custom_id,
        editable=False,
    )
    pin = models.CharField(max_length=200,default='',blank=False,db_default='')
    campus = models.ForeignKey(Campus,on_delete=models.SET_NULL,null=True,blank=False)
    is_used = models.BooleanField(default=False)
    use_count = models.IntegerField(default=0)


    def save(self,*args,**kwargs):
        if not self.pin:
            school_initials = ''
            school_name_words = self.campus.school.name.strip().split(' ')
            for word in school_name_words:
                school_initials+=word[0]
                while True:
                    pin =  f'{school_initials}{datetime.now().year}{str(round(random.random() * 99999999999999999999))[:10]}'
                    try:
                        ReportPin.objects.get(pin = pin )
                    except ObjectDoesNotExist:
                        self.pin = pin
                        break
        super(ReportPin,self).save()


    def __str__(self):
        try:
            return self.pin
        except Exception:
            return str(self.id)

class Report(models.Model):
    
    id = models.CharField(
        primary_key=True,
        max_length=50,
        default=generate_custom_id,
        editable=False,
    )
    student_school_profile = models.ForeignKey(StudentSchoolProfile,on_delete=models.SET_NULL,null=True,default=None)
    scores = models.ManyToManyField(Score,default='')
    term = models.ForeignKey(Term,on_delete=models.DO_NOTHING,default = None)
    student_class = models.ForeignKey(Class,on_delete=models.SET_NULL,null=True,blank=True,default=None)
    comment= models.CharField(default='',max_length=200,blank=True)
    pin = models.ForeignKey(ReportPin,on_delete=models.SET_NULL,null=True,blank=True,default=None)
    days_present = models.IntegerField(default=0)
    days_absent = models.IntegerField(default=0)
    term_days = models.IntegerField(default=60)
    
    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['student_school_profile','term'],name='unique_report')
        ]

        db_table = 'report'


    def save(self,*args,**kwargs):

        super(Report,self).save()



    def __str__(self):
        try:
            return f"{self.student.user.first_name}"
        except Exception:
            return str(self.id)