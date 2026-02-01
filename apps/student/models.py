from datetime import datetime
import random
from django.core.exceptions import ObjectDoesNotExist
from django.db import models,IntegrityError
from apps.academy.models import AcademicCycle, Department, School, Session, SchoolClass, Subject,Campus
from apps.authentication.models import Profile, User
from apps.classrooms.models import Classroom
from apps.pay.models import Payment
from apps.utils.files import upload_student_files
from apps.utils.uuid_generator import generate_custom_id
import secrets
import string



def generate_public_id():
    """Generate a random alphanumeric ID of specified length."""
    characters = string.digits
    return ''.join(secrets.choice(characters) for _ in range(10))

class Student(models.Model):
    id = models.CharField(
        primary_key=True,
        max_length=50,
        default=generate_custom_id,
        editable=False,
    )
    user= models.OneToOneField(User,on_delete=models.CASCADE, default='')
    campus = models.ForeignKey(Campus,on_delete=models.SET_NULL,null=True, default='',)
    school = models.ForeignKey(School,models.CASCADE,null=True, default=None, blank=True,)
    school_class = models.ForeignKey(SchoolClass,on_delete=models.SET_NULL,null=True, default='',)
    date_admitted= models.DateField(auto_now=True,null=True)
    passport_photograph= models.FileField(default='',blank=True,upload_to= upload_student_files)
    last_report_card = models.FileField( default='',blank=True,upload_to= upload_student_files,)
    created_by= models.ForeignKey(User,on_delete=models.SET_NULL,null=True, default='',related_name='created_by')
    sidn = models.CharField(default='',max_length=200,blank=True)
    password = models.CharField(max_length=100, default='')
    mode = models.CharField(max_length=100, default='')
    is_deleted = models.BooleanField(default=False)
    is_admin_created = models.BooleanField(default=False)
    is_parent_created = models.BooleanField(default=False)
    graduated = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now=True)
   
    def __str__(self) -> str:
        try:
            return f'Student|{self.user.email}'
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
                    sidn =  f'{school_initials}/{self.school_class.index}/{str(round(random.random() * 9999999999999999))[:5]}/{datetime.now().year}'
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
    public_id =  models.CharField(
        max_length=50,
        default= '',
        blank=True,
    )
    user = models.ForeignKey(User, models.CASCADE, default='',)
    school = models.ForeignKey(School,models.CASCADE,null=True, default=None, blank=True,)
    date_time_added = models.DateTimeField(auto_now=True,null=True, blank=True)
    campus = models.ForeignKey(Campus,on_delete=models.SET_NULL,null=True,  blank=True, default=None)
    department = models.ForeignKey(Department,on_delete=models.SET_NULL,null=True,  blank=True, default=None)
    school_class = models.ForeignKey(SchoolClass,on_delete=models.SET_NULL,null=True, default=None,)
    is_deleted = models.BooleanField(default=False)
    is_current = models.BooleanField(default=True)
    is_admin_created = models.BooleanField(default=False)
    is_parent_created = models.BooleanField(default=False)
    sidn = models.CharField(default='',max_length=200,blank=True)
    guardian_phone_number = models.CharField(default='',max_length=200,blank=True)
    guardian_email = models.CharField(default='',max_length=200,blank=True)
    guardian_full_name = models.CharField(default='',max_length=200,blank=True)
    relationship_with_guardian = models.CharField(default='',max_length=200,blank=True)
    ai_review = models.JSONField(default=dict)
    password = models.CharField(max_length=100, default='')


    class Meta:
        
        db_table = 'student_school_profiles'


    def __str__(self):
        try:
            return f"{self.user.first_name} {self.school.name}"
        except Exception:
            return str(self.id)
        
    def save(self, *args, **kwargs):
        if self.public_id:
            return super().save(*args, **kwargs)

        for _ in range(5):
            self.public_id = generate_public_id()
            try:
                return super().save(*args, **kwargs)
            except IntegrityError:
                self.public_id = None

        raise RuntimeError("Failed to generate unique public_id")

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
    class_applied_for = models.ForeignKey(SchoolClass, models.CASCADE, default=None, blank=True, null=True,)
    learning_mode = models.CharField(max_length=100, default='',blank=False,choices=(('hybrid','hybrid'),('solo','solo')))
    session = models.ForeignKey(Session, models.SET_NULL, default='', blank=True, null=True)
    payment = models.ForeignKey(Payment,null=True,on_delete=models.SET_NULL,  default=None, blank=True, )
    status = models.CharField(max_length=100, default='awaiting payment',blank=False,choices=(('not started','not started'),
                                                                                         ('in progress','in progress'),
                                                                                         ('completed','completed'),
                                                                                         ('awaiting payment','awaiting payment')))
    admission_status = models.CharField(max_length=200,default='pending')
    date_time_added = models.DateTimeField(auto_now=True,null=True, blank=True)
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
            student = Student.objects.create(user=self.user,campus=self.campus,school_class =self.class_applied_for,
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
    user = models.ForeignKey(User, models.SET_NULL, default='', blank=True, null=True)
    session = models.ForeignKey(Session, models.SET_NULL, default='', blank=True, null=True)
    status = models.CharField(max_length=100, default='not started',blank=False,choices=(('not started','not started'),
                                                                                         ('in progress','in progress'),
                                                                                         ('completed','completed')))
    date_time_added = models.DateTimeField(auto_now=True,null=True, blank=True)
    payment = models.ForeignKey(Payment,null=True,on_delete=models.SET_NULL,  default=None, blank=True,)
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
    user = models.ForeignKey(User,on_delete=models.CASCADE,null=True)
    student_school_profile = models.ForeignKey(StudentSchoolProfile,on_delete=models.CASCADE,null=True)
    subject = models.ForeignKey(Subject,on_delete=models.SET_NULL,null=True, default=None)
    scores = models.JSONField(default=dict)
    ca = models.IntegerField(default=0)
    test = models.IntegerField(default=0)
    mid_term_project = models.IntegerField(default=0)
    mid_term_exam = models.IntegerField(default=0)
    final_exam = models.IntegerField(default=0)
    total = models.IntegerField(default=0)
    grade = models.CharField(default='',blank=True,max_length=10)
    comment= models.CharField(default='',max_length=200,blank=True)
    academic_cycle = models.ForeignKey(AcademicCycle, models.CASCADE, default=None, blank=True, null=True)
    school = models.ForeignKey(School,on_delete=models.CASCADE,null=True,default=None)
    campus = models.ForeignKey(Campus,on_delete=models.SET_NULL,null=True,default=None)
    school_class = models.ForeignKey(SchoolClass,on_delete=models.SET_NULL,null=True,default=None)
    is_published = models.BooleanField(default=False)

    # @property
    # def total(self):
    #     return float(self.test) + float(self.final_exam)

    def __str__(self):
        return f"{self.student_school_profile.student.user.get_full_name()} | {self.subject} | {self.academic_cycle.name} => {self.total}"
    
    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['student_school_profile','subject','academic_cycle'],name='unique_score')
        ]


    def set_grade(self):
        total = self.total

        if total >= 70:
            self.grade = 'A'
        elif total >= 60:
            self.grade = 'B'
        elif total >= 50:
            self.grade = 'C'
        elif total >= 45:
            self.grade = 'D'
        else:
            self.grade = 'F'


    def save(self,*args,**kwargs):
        if isinstance(self.scores, dict):
            self.total = sum(self.scores.values())
        else:
            self.total = 0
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
    user = models.ForeignKey(User,on_delete=models.CASCADE,null=True,default=None)
    scores = models.ManyToManyField(Score,default='')
    academic_cycle = models.ForeignKey(AcademicCycle, models.CASCADE, default=None, blank=True, null=True)
    school_class = models.ForeignKey(SchoolClass,on_delete=models.SET_NULL,null=True,blank=True,default=None)
    classroom = models.ForeignKey(Classroom,on_delete=models.SET_NULL,null=True,blank=True,default=None)
    school = models.ForeignKey(School,on_delete=models.CASCADE,null=True,blank=True,default=None)
    campus = models.ForeignKey(Campus,on_delete=models.SET_NULL,null=True,blank=True,default=None)
    comment= models.CharField(default='',max_length=200,blank=True)
    pin = models.ForeignKey(ReportPin,on_delete=models.SET_NULL,null=True,blank=True,default=None)
    days_present = models.IntegerField(default=0)
    days_absent = models.IntegerField(default=0)
    academic_cycle_cycle_days = models.IntegerField(default=60)
    average_score = models.DecimalField(max_digits=6, decimal_places=2, null=True, blank=True)
    rank = models.PositiveIntegerField(null=True, blank=True)  # class rank
    grade = models.CharField(max_length=5, blank=True, null=True)
    remarks = models.TextField(blank=True, null=True)
    generated_at = models.DateTimeField(auto_now=True)
    
    def calculate_totals_and_average(self):
        scores_qs = self.scores.all()
        totals = [s.total for s in scores_qs]
        total_score = sum(totals) if totals else 0
        average = (total_score / len(totals)) if totals else 0
        self.total_score = total_score
        self.average = average
        self.save()
        return self.total_score, self.average

    
    class Meta:
        ordering = ["-generated_at"]
        constraints = [
            models.UniqueConstraint(fields=['student_school_profile','academic_cycle'],name='unique_report')
        ]

        db_table = 'report'


    def save(self,*args,**kwargs):
        if not self.user:
            if self.student_school_profile:
                self.user = self.student_school_profile.user
        super(Report,self).save()   



    def __str__(self):
        try:
            return f"{self.student_school_profile.student.user.first_name}"
        except Exception:
            return str(self.id)




class PromotionHistory(models.Model):
    AUTO = "auto"
    MANUAL = "manual"

    PROMOTION_TYPES = [
        (AUTO, "Automatic"),
        (MANUAL, "Manual"),
    ]

    student_school_profile = models.ForeignKey(StudentSchoolProfile, on_delete=models.CASCADE, related_name="promotion_history")
    from_class = models.ForeignKey(SchoolClass, on_delete=models.SET_NULL, null=True, related_name="promoted_from")
    to_class = models.ForeignKey(SchoolClass, on_delete=models.SET_NULL, null=True, related_name="promoted_to")
    promotion_type = models.CharField(max_length=10, choices=PROMOTION_TYPES)
    performed_by = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL)
    reason = models.TextField(blank=True, null=True)
    promoted_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-promoted_at"]

    def __str__(self):
        return f"{self.student_school_profile.student.user.get_full_name()} {self.from_class} -> {self.to_class} ({self.promotion_type})"
