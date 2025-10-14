# academic/models.py
from datetime import datetime, timezone
from django.db import models
from apps.authentication.models import User

# keep your helper imports (adjust paths if needed)
from apps.utils.uuid_generator import generate_custom_id
from apps.utils.files import upload_school_file


# ---------- School / Section ----------
class Section(models.Model):
    id = models.CharField(primary_key=True, max_length=50, default=generate_custom_id, editable=False)
    name = models.CharField(max_length=200, default='', blank=False)
    index = models.IntegerField(default=0)

    def __str__(self):
        return self.name
    
class Curriculum(models.Model):
    id = models.CharField(primary_key=True, max_length=50, default=generate_custom_id, editable=False)
    name = models.CharField(max_length=200, default='', blank=False)

    def __str__(self):
        return self.name



class SchoolClass(models.Model):
    id = models.CharField(primary_key=True, max_length=50, default=generate_custom_id, editable=False)
    index = models.IntegerField(default=0)
    section = models.ForeignKey(Section, on_delete=models.SET_NULL, null=True, blank=True)
    name = models.CharField(max_length=100)   # e.g. "Primary 1"
    level = models.PositiveIntegerField()     # numeric ordering
    next_class = models.ForeignKey("self", on_delete=models.SET_NULL, null=True, blank=True, related_name="previous_class")

    class Meta:
        ordering = ["level"]

    def __str__(self):
        return f"{self.name}"


class Subject(models.Model):
    id = models.CharField(primary_key=True, max_length=50, default=generate_custom_id, editable=False)
    name = models.CharField(default='', max_length=200, blank=True)
    code = models.CharField(max_length=20, default='', blank=True)
    created_by = models.ForeignKey(User,on_delete=models.SET_NULL,null=True, default=None)

    class Meta:
        unique_together= ('name','code',)


    def __str__(self):
        return f"{self.name}"


class Topics(models.Model):
    id = models.CharField(
        primary_key=True,
        max_length=50,
        default=generate_custom_id,
        editable=False,
    )
    subject = models.ForeignKey(Subject, on_delete=models.SET_NULL,null=True,blank=True)
    topic_class = models.ForeignKey(SchoolClass, on_delete=models.SET_NULL,null=True,blank=True)
    title = models.CharField(max_length=50, default='',)
    country = models.CharField(max_length=50, default='',)
    duration = models.IntegerField(blank=True, null=True)
    index = models.IntegerField(default=0)
    term_level =  models.IntegerField(default=0)
    class Meta:
        
        db_table = 'topics'

    def __str__(self):
        return f"{self.title}"
        # return f"{self.subject.name} {self.title}"




class School(models.Model):

    id = models.CharField(primary_key=True, max_length=50, default=generate_custom_id, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, null=True, blank=True)
    curriculum = models.CharField(max_length=200, default='', blank=True)
    category = models.CharField(max_length=200, default='', blank=True)
    subjects = models.ManyToManyField(Subject, default=None, blank=True)
    classes = models.ManyToManyField(SchoolClass, default=None, blank=True)
    topics = models.ManyToManyField(Topics, default=None, blank=True)
    name = models.CharField(default='', max_length=200, blank=True)
    location = models.CharField(default='', max_length=500, blank=True)
    motto = models.CharField(default='', max_length=500, blank=True)
    school_id = models.CharField(default='', max_length=200, blank=True)
    logo = models.ImageField(upload_to=upload_school_file, blank=True, null=True)
    signature = models.ImageField(upload_to=upload_school_file, blank=True, null=True)
    mode = models.CharField(default='', max_length=200, blank=True)
    gender = models.CharField(default='', max_length=200, blank=True)
    require_report_pin = models.BooleanField(default=False)
    is_deleted = models.BooleanField(default=False)
    session_span =models.CharField(max_length=10, default='cross')
    country = models.CharField(default='', max_length=200, blank=True)
    academic_cycle = models.CharField(max_length=10, default='term')
    # Promotion settings
    auto_promote_all = models.BooleanField(default=True)
    promotion_pass_mark = models.PositiveIntegerField(default=40)  # used if auto_promote_all=False
    delivery_mode = models.CharField(
        max_length=10, default='',)
    # class Meta:
    #     db_table = 'schools'

    def __str__(self):
        return self.name


# ---------- Campus / Class / Subject ----------
class Campus(models.Model):
    id = models.CharField(primary_key=True, max_length=50, default=generate_custom_id, editable=False)
    school = models.ForeignKey(School, on_delete=models.CASCADE, null=True)
    name = models.CharField(default='', max_length=200, blank=True)
    address = models.CharField(default='', max_length=500, blank=True)
    longitude = models.CharField(default='', max_length=20, blank=True)
    latitude = models.CharField(default='', max_length=20, blank=True)
    campus_id = models.CharField(default='', max_length=200, blank=True)
    photo = models.ImageField(upload_to=upload_school_file, blank=True, null=True)
    sections = models.ManyToManyField(Section, blank=True)
    mode = models.CharField(default='', max_length=200, blank=True)
    country = models.CharField(default='', max_length=200, blank=True)
    gender = models.CharField(default='', max_length=200, blank=True)
    admins = models.ManyToManyField(User, blank=True)
    attendace_mode = models.CharField(max_length=20, blank=True, default='', choices=(('qr_code', 'qr_code'), ('location', 'location')))
    is_deleted = models.BooleanField(default=False)
    school_country = models.BooleanField(default=True)

    class Meta:
        db_table = 'campuses'

    def __str__(self):
        return self.name


# ---------- Session / Terms ----------
class Session(models.Model):
    id = models.CharField(primary_key=True, max_length=50, default=generate_custom_id, editable=False)
    school = models.ForeignKey(School, on_delete=models.CASCADE, null=True)
    month = models.CharField(default='', blank=True, max_length=20)
    start_date = models.DateField(default=datetime.now, blank=True)
    end_date = models.DateField(default=datetime.now, blank=True)
    foundation_start_date = models.DateField(default=datetime.now, blank=True)
    foundation_end_date = models.DateField(default=datetime.now, blank=True)
    tuition_fee = models.IntegerField(default=0)
    name = models.CharField(max_length=200, default='', blank=True)
    start_year = models.IntegerField(default=0)
    end_year = models.IntegerField(default=0)
    is_current = models.BooleanField(default=False)
    is_past = models.BooleanField(default=False)
    year = models.CharField(max_length=9, default='')  # e.g. "2025/2026"
    created_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(User,on_delete=models.SET_NULL,null=True, default=None)

    class Meta:
        db_table = 'session'
        unique_together= ('school','start_year','end_year')


    def __str__(self):
        return f'{self.name or self.year}'

    def is_expired(self):
        return timezone.now().date() > self.end_date

    def save(self, *args, **kwargs):
        # default name as start/end year
        try:
            self.name = f'{self.start_year}/{self.end_year}'
        except Exception:
            pass

        # mark current session logic (example: if current month >= 9 and start_year == this year)
        try:
            if self.start_year == datetime.now().year:
                Session.objects.filter(is_current=True, school=self.school).update(is_current=False)
                self.is_current = True
        except Exception:
            pass

        if self.end_year < datetime.now().year:
            self.is_past = True

        super(Session, self).save(*args, **kwargs)

class Term(models.Model):
    id = models.CharField(primary_key=True, max_length=50, default=generate_custom_id, editable=False)
    name = models.CharField(default='', max_length=200, blank=True)
    session = models.ForeignKey(Session, on_delete=models.CASCADE, blank=True, default=None, related_name='terms')
    index = models.IntegerField(default=0)
    start_date = models.DateField(default=datetime.now, blank=True)
    end_date = models.DateField(default=datetime.now, blank=True)
    is_current = models.BooleanField(default=False)
    is_past = models.BooleanField(default=False)
    created_by = models.ForeignKey(User,on_delete=models.SET_NULL,null=True, default=None)

    class Meta:
        db_table = 'term'
        ordering = ['session', 'index']

    def __str__(self):
        return f"{self.session.name} - {self.name or f'Term {self.index}'}"

    def save(self, *args, **kwargs):
        # set human readable name based on index for default 3-term system
        terms = ['First', 'Second', 'Third']
        try:
            if self.index and 1 <= self.index <= len(terms):
                self.name = f"{terms[self.index - 1]} Term"
        except Exception:
            pass
        super(Term, self).save(*args, **kwargs)


class TestType(models.Model):
    id = models.CharField(primary_key=True, max_length=50, default=generate_custom_id, editable=False)
    name = models.CharField(default='', max_length=200, blank=True)
    code = models.CharField(max_length=20, default='', blank=True)
    school = models.ForeignKey(School, on_delete=models.CASCADE, null=True)
    is_graded = models.BooleanField(default=True)
    show_on_report = models.BooleanField(default=True)
    created_by = models.ForeignKey(User,on_delete=models.SET_NULL,null=True, default=None)

    def __str__(self):
        return f"{self.name}"

class AcademicCycle(models.Model):
    id = models.CharField(primary_key=True, max_length=50, default=generate_custom_id, editable=False)
    name = models.CharField(default='', max_length=200, blank=True)
    session = models.ForeignKey(Session, on_delete=models.CASCADE, blank=True, default=None,)
    index = models.IntegerField(default=0)
    start_date = models.DateField(default=datetime.now, blank=True)
    end_date = models.DateField(default=datetime.now, blank=True)
    is_current = models.BooleanField(default=False)
    is_past = models.BooleanField(default=False)
    created_by = models.ForeignKey(User,on_delete=models.SET_NULL,null=True, default=None)

    class Meta:
        db_table = 'academic_cycles'
        ordering = ['session', 'index']

    def __str__(self):
        return f"{self.session.name} - {self.name or f'{self.session.school.academic_cycle} {self.index}'}"

    def save(self, *args, **kwargs):
        # set human readable name based on index for default 3-term system
        terms = ['First', 'Second', 'Third','Fourth','Fifth','Sixth','Seventh', 'Eight', 'Ninth','Tenth','Eleventh', 'Twelveth']
        try:
            if self.index and 1 <= self.index <= len(terms):
                self.name = f"{terms[self.index - 1]} {self.session.school.academic_cycle}"
        except Exception:
            pass
        try:
            if self.is_current:
                AcademicCycle.objects.filter(is_current=True, session=self.session).update(is_current=False, is_past=True)
                self.is_current = True
                self.is_past = False
        except Exception:
            pass
        super(AcademicCycle, self).save(*args, **kwargs)

    

class Semester(models.Model):
    id = models.CharField(primary_key=True, max_length=50, default=generate_custom_id, editable=False)
    name = models.CharField(default='', max_length=200, blank=True)
    session = models.ForeignKey(Session, on_delete=models.CASCADE, blank=True, default=None, related_name='session')
    index = models.IntegerField(default=0)
    start_date = models.DateField(default=datetime.now, blank=True)
    end_date = models.DateField(default=datetime.now, blank=True)
    is_current = models.BooleanField(default=False)
    is_past = models.BooleanField(default=False)
    created_by = models.ForeignKey(User,on_delete=models.SET_NULL,null=True, default=None)

    class Meta:
        db_table = 'semesters'
        ordering = ['session', 'index']

    def __str__(self):
        return f"{self.session.name} - {self.name or f'Semester {self.index}'}"

    def save(self, *args, **kwargs):
        # set human readable name based on index for default 3-Term system
        terms = ['First', 'Second', 'Third']
        try:
            if self.index and 1 <= self.index <= len(terms):
                self.name = f"{terms[self.index - 1]} Semester"
        except Exception:
            pass
        super(Semester, self).save(*args, **kwargs)

    
    
# ---------- Promotion ----------
class PromotionRule(models.Model):
    AUTO = "auto"
    MANUAL = "manual"
    GRADE_BASED = "grade"

    CRITERIA_CHOICES = [
        (AUTO, "Automatic"),
        (MANUAL, "Manual"),
        (GRADE_BASED, "Grade Based"),
    ]

    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name="promotion_rules")
    current_class = models.ForeignKey(SchoolClass, on_delete=models.CASCADE, related_name="promotion_from")
    next_class = models.ForeignKey(SchoolClass, on_delete=models.CASCADE, related_name="promotion_to")
    criteria = models.CharField(max_length=10, choices=CRITERIA_CHOICES, default=AUTO)
    min_average = models.DecimalField(max_digits=6, decimal_places=2, null=True, blank=True, help_text="Optional per-rule threshold")

    class Meta:
        db_table = 'promotion_rules'

    def __str__(self):
        return f"{self.school.name}: {self.current_class.name} -> {self.next_class.name} ({self.criteria})"


class Feedback(models.Model):
    # FEEDBACK_TYPES = [
    #     ("idea", "Idea 💡"),
    #     ("bug", "Bug 🐛"),
    #     ("thought", "Thought 💭"),
    # ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="feedbacks")
    # feedback_type = models.CharField(max_length=20, choices=FEEDBACK_TYPES, default="thought")
    message = models.TextField()
    date_time_added = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.user.first_name} - {self.message}"
    

class Attendance(models.Model):
    id = models.CharField(
        primary_key=True,
        max_length=50,
        default=generate_custom_id,
        editable=False,
    )
    
    user= models.ForeignKey(User, on_delete=models.SET_NULL,null=True,blank=True)
    clock_in_date_time = models.DateTimeField(null=True)
    clock_out_date_time = models.DateTimeField(null=True)
    is_clocked_in = models.BooleanField(default=False)
    is_clocked_out = models.BooleanField(default=False)
    campus = models.ForeignKey(Campus,on_delete=models.SET_NULL,blank=False,default='',null=True)

    def __str__(self) -> str:
        return f'{self.user.get_full_name()} {self.clock_in_date_time}'

    class Meta:
        
        db_table = 'attendances'








class TeacherInvite(models.Model):
    id = models.CharField(
        primary_key=True,
        max_length=50,
        default=generate_custom_id,
        editable=False,
    )
    
    # user=models.ForeignKey(User,on_delete=models.CASCADE,null=True,blank=False)
    email = models.EmailField(max_length=254, default='', blank=False)
    school=models.ForeignKey(School,on_delete=models.CASCADE,null=True,blank=False)
    date_time_added = models.DateTimeField(auto_now=True)
    is_accepted = models.BooleanField(default=False)
    is_rejected = models.BooleanField(default=False)
    is_deleted = models.BooleanField(default=False)
    invited_by = models.ForeignKey(User,on_delete=models.CASCADE,null=True,blank=False,related_name='invited_by')
    class Meta:
        
        db_table = 'teacherinvites'


    def __str__(self):
        return self.email + ' '+ str(self.school.name)

    # def save(self,*args,**kwargs):
    #     if self.name == 'Premium':
    #         self.price=5000
    #     super(JoinRequest,self).save()

    def delete(self,*args,**kwargs):
        self.is_deleted = True
        super(TeacherInvite,self).save()


class Organization(models.Model):
    id = models.CharField(primary_key=True, max_length=50, default=generate_custom_id, editable=False)
    name = models.CharField(default='', max_length=200, blank=True)
    user = models.ForeignKey(User,on_delete=models.CASCADE, default=None,)
    is_deleted = models.BooleanField(default=False)

    class Meta:
        db_table = 'organizations'

    def __str__(self):
        return f"{self.name}"

    def delete(self,*args,**kwargs):
        self.is_deleted = True
        super(Organization,self).save()

    def save(self, *args, **kwargs):
        super(Organization, self).save(*args, **kwargs)
