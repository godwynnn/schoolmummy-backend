# academic/models.py
from datetime import datetime
from django.utils import timezone

from django.db import models
from django.utils.text import slugify
from apps.authentication.models import User
from django.db import models
from django.core.validators import RegexValidator
# keep your helper imports (adjust paths if needed)
from apps.utils.uuid_generator import generate_custom_id
from apps.utils.files import upload_school_file
import secrets, string



class BaseModel(models.Model):
    id = models.CharField(primary_key=True, max_length=50, default=generate_custom_id, editable=False)
    created_at = models.DateTimeField(default=timezone.now, editable=False)
    updated_at = models.DateTimeField(auto_now=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        abstract = True
        ordering = ['-created_at']

class MediaAsset(BaseModel):
    class MediaType(models.TextChoices):
        IMAGE = "image"
        VIDEO = "video"
        DOCUMENT = "document"

    file = models.FileField(upload_to="uploads/%Y/%m/%d/")
    media_type = models.CharField(
        max_length=20,
        choices=MediaType.choices,
        default=MediaType.IMAGE,
    )

    alt_text = models.CharField(max_length=255, blank=True, null=True)
    caption = models.TextField(blank=True, null=True)

    user = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="uploaded_media_assets",
    )


    def __str__(self):
        return self.alt_text or str(self.file)
    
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


class Subject(models.Model):
    id = models.CharField(primary_key=True, max_length=50, default=generate_custom_id, editable=False)
    name = models.CharField(default='', max_length=200, blank=True)
    code = models.CharField(max_length=20, default='', blank=True)
    created_by = models.ForeignKey(User,on_delete=models.SET_NULL,null=True, default=None)

    class Meta:
        unique_together= ('name','code',)


    def __str__(self):
        return f"{self.name}"



class Lesson(models.Model):
    id = models.CharField(primary_key=True, max_length=50, default=generate_custom_id, editable=False)
    index = models.IntegerField(default=0)
    description = models.TextField(max_length=5000, default='',)
    instruction = models.TextField(max_length=5000, default='',)
    content = models.TextField(max_length=5000, default='',)
    title = models.CharField(max_length=100)   # e.g. "Primary 1"
    created_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(User,on_delete=models.SET_NULL,null=True, default=None)
    file = models.FileField(default='')
    media = models.ManyToManyField(MediaAsset, blank=True, related_name='lessons')

    class Meta:
        ordering = ["index"]

    def __str__(self):
        return f"{self.title}"



class Topics(models.Model):
    id = models.CharField(
        primary_key=True,
        max_length=50,
        default=generate_custom_id,
        editable=False,
    )
    lesson = models.ForeignKey(Lesson, on_delete=models.SET_NULL,null=True,blank=True, related_name='topics')
    subject = models.ForeignKey(Subject, on_delete=models.SET_NULL,null=True,blank=True)
    # topic_class = models.ForeignKey(SchoolClass, on_delete=models.SET_NULL,null=True,blank=True)
    title = models.CharField(max_length=50, default='',)
    description = models.TextField(max_length=5000, default='',)
    duration = models.IntegerField(blank=True, null=True)
    file = models.FileField(default='')
    media = models.ManyToManyField(MediaAsset, blank=True, related_name='topic')
    index = models.IntegerField(default=0)
    term_level =  models.IntegerField(default=0)
    created_by = models.ForeignKey(User,on_delete=models.SET_NULL,null=True, default=None)
    
    class Meta:
        
        db_table = 'topics'

    def __str__(self):
        return f"{self.title}"
        # return f"{self.subject.name} {self.title}"


class Module(models.Model):
    id = models.CharField(
        primary_key=True,
        max_length=50,
        default=generate_custom_id,
        editable=False,
    )
    topic = models.ForeignKey(Topics, on_delete=models.SET_NULL,null=True,blank=True, related_name='modules')
    title = models.CharField(max_length=50, default='',)
    content_type = models.CharField(max_length=50, default='',)
    description = models.TextField(max_length=5000, default='',)
    instruction = models.TextField(max_length=1000, default='',)
    content = models.TextField(max_length=5000, default='',blank=True)
    index = models.PositiveIntegerField(default=0)
    points = models.PositiveIntegerField(default=0)
    is_graded = models.BooleanField(default=False)
    file = models.FileField(default=None, blank=True)
    media = models.ManyToManyField(MediaAsset, blank=True, related_name='module')
    created_by = models.ForeignKey(User,on_delete=models.SET_NULL,null=True, default=None)

    class Meta:
        
        db_table = 'modules'

    def __str__(self):
        return f"{self.title}"
        # return f"{self.subject.name} {self.title}"




class School(models.Model):

    id = models.CharField(primary_key=True, max_length=50, default=generate_custom_id, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, null=True, blank=True)
    admins = models.ManyToManyField(User, default=None, blank=True, related_name="school_admins")
    curriculum = models.CharField(max_length=200, default='', blank=True)
    category = models.CharField(max_length=200, default='', blank=True)
    subjects = models.ManyToManyField(Subject, default=None, blank=True)
    longitude = models.CharField(default='', max_length=20, blank=True)
    latitude = models.CharField(default='', max_length=20, blank=True)
    name = models.CharField(default='', max_length=200, blank=True)
    address = models.CharField(default='', max_length=500, blank=True)
    location = models.CharField(default='', max_length=500, blank=True)
    slug = models.SlugField(max_length=500, blank=True, unique=False)
    motto = models.CharField(default='', max_length=500, blank=True)
    school_id = models.CharField(default='', max_length=200, blank=True)
    logo = models.ImageField(upload_to=upload_school_file, blank=True, null=True)
    signature = models.ImageField(upload_to=upload_school_file, blank=True, null=True)
    mode = models.CharField(default='', max_length=200, blank=True)
    gender = models.CharField(default='', max_length=200, blank=True)
    require_report_pin = models.BooleanField(default=False)
    is_deleted = models.BooleanField(default=False)
    session_span =models.CharField(max_length=10, default='cross')
    settings = models.JSONField(default=dict,blank=True)
    country = models.CharField(default='', max_length=200, blank=True)
    academic_cycles_per_year = models.PositiveIntegerField(default=3)
    academic_cycle_type = models.CharField(max_length=10, default='term')
    academic_class_name = models.CharField(max_length=10, default='class')
    # Promotion settings9
    auto_promote_all = models.BooleanField(default=True)
    promotion_pass_mark = models.PositiveIntegerField(default=40)  # used if auto_promote_all=False
    session_start_month = models.PositiveIntegerField(default=9)  # used if auto_promote_all=False
    session_end_month = models.PositiveIntegerField(default=7)  # used if auto_promote_all=False
    delivery_mode = models.CharField(
        max_length=10, default='',blank=True)
    # class Meta:
    #     db_table = 'schools'
    created_at = models.DateTimeField(default=timezone.now)

    def __str__(self):
        return self.name

    # def delete(self,*args,**kwargs):
    #     self.is_deleted = True
    #     super(School,self).save()


    def save(self, *args, **kwargs):
        if not self.slug:
            base_slug = slugify(self.name)
            slug_candidate = base_slug
            # import inside method to avoid global import changes
            # append random digits (1 to 10 chars) until slug is unique (excluding this instance)
            while School.objects.filter(slug=slug_candidate).exclude(pk=self.pk).exists():
                rand_len = secrets.randbelow(10) + 1  # 1..10
                random_digits = ''.join(secrets.choice(string.digits) for _ in range(rand_len))
                slug_candidate = f"{base_slug}-{random_digits}"
            self.slug = slug_candidate
        super(School, self).save(*args, **kwargs)
    

# schools/models/branding.py (or core/models.py)



class Branding(models.Model):
    school = models.OneToOneField(
       School,
        on_delete=models.CASCADE,
        related_name="branding",
        null=True,
        blank=True,
    )

    # Contact emails
    email_1 = models.EmailField(blank=True, null=True)
    email_2 = models.EmailField(blank=True, null=True)
    email_3 = models.EmailField(blank=True, null=True)

    # Phone numbers (E.164-ish but flexible for local formats)
    phone_regex = RegexValidator(
        regex=r"^\+?[\d\s\-]{7,20}$",
        message="Enter a valid phone number."
    )

    phone_number_1 = models.CharField(
        max_length=20, validators=[phone_regex], blank=True, null=True
    )
    phone_number_2 = models.CharField(
        max_length=20, validators=[phone_regex], blank=True, null=True
    )
    phone_number_3 = models.CharField(
        max_length=20, validators=[phone_regex], blank=True, null=True
    )

    # Visual identity
    primary_color = models.CharField(max_length=7, blank=True, null=True)   # e.g. #1A73E8
    secondary_color = models.CharField(max_length=7, blank=True, null=True)
    hero_heading = models.CharField(max_length=200, blank=True, null=True)
    hero_sub_heading = models.CharField(max_length=200, blank=True, null=True)

    logo = models.ForeignKey(
        MediaAsset,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="branding_logos",
    )
    hero_image = models.ForeignKey(
        MediaAsset,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="branding_hero_images",
    )

    # Content
    about_us = models.TextField(blank=True, null=True)
    mission = models.TextField(blank=True, null=True)
    vision = models.TextField(blank=True, null=True)

    # Media
    facilities = models.ManyToManyField(
        MediaAsset,
        blank=True,
        related_name="branding_facilities",
    )

    gallery = models.ManyToManyField(
        MediaAsset,
        blank=True,
        related_name="branding_gallery",
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Branding – {self.school.name if self.school else 'Unassigned'}"

class SchoolClass(models.Model):
    id = models.CharField(primary_key=True, max_length=50, default=generate_custom_id, editable=False)
    school = models.ForeignKey(School, on_delete=models.CASCADE, null=True)
    index = models.IntegerField(default=0)
    name = models.CharField(max_length=100)   # e.g. "Primary 1"
    next_class = models.ForeignKey("self", on_delete=models.SET_NULL, null=True, blank=True, related_name="previous_class")
    created_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(User,on_delete=models.SET_NULL,null=True, default=None)
    lessons = models.ManyToManyField(Lesson,default='',blank=True, related_name='school_class')
    class Meta:
        ordering = ["index"]

    def __str__(self):
        return f"{self.name}"
    

# ---------- Campus / Class / Subject ----------
class Campus(models.Model):
    id = models.CharField(primary_key=True, max_length=50, default=generate_custom_id, editable=False)
    school = models.ForeignKey(School, on_delete=models.CASCADE, null=True, related_name = "campuses")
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
    created_at = models.DateTimeField(default=timezone.now)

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
    

class Faculty(models.Model):
    id = models.CharField(primary_key=True, max_length=50, default=generate_custom_id, editable=False)
    name = models.CharField(default='', max_length=200, blank=True)
    code = models.CharField(max_length=20, default='', blank=True)
    school = models.ForeignKey(School, on_delete=models.CASCADE, null=True)
    created_by = models.ForeignKey(User,on_delete=models.SET_NULL,null=True, default=None)

    def __str__(self):
        return f"{self.name}"
    
class Department(models.Model):
    id = models.CharField(primary_key=True, max_length=50, default=generate_custom_id, editable=False)
    name = models.CharField(default='', max_length=200, blank=True)
    code = models.CharField(max_length=20, default='', blank=True)
    school = models.ForeignKey(School, on_delete=models.CASCADE, null=True)
    faculty = models.ForeignKey(Faculty, on_delete=models.CASCADE, null=True)
    created_by = models.ForeignKey(User,on_delete=models.SET_NULL,null=True, default=None)

    def __str__(self):
        return f"{self.name}"


class Level(models.Model):
    id = models.CharField(primary_key=True, max_length=50, default=generate_custom_id, editable=False)
    index = models.IntegerField(default=0)
    name = models.CharField(max_length=100)   # e.g. "Primary 1"
    next_class = models.ForeignKey("self", on_delete=models.SET_NULL, null=True, blank=True, related_name="previous_class")

    class Meta:
        ordering = ["index"]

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
        return f"{self.session.name} - {self.name or f'{self.session.school.academic_cycle_type} {self.index}'}"

    def save(self, *args, **kwargs):
        # set human readable name based on index for default 3-term system
        cycles = ['First', 'Second', 'Third','Fourth','Fifth','Sixth','Seventh', 'Eight', 'Ninth','Tenth','Eleventh', 'Twelveth']
        try:
            if self.index and 1 <= self.index <= len(cycles):
                self.name = f"{cycles[self.index - 1]} {self.session.school.academic_cycle_type}"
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
        cycles = ['First', 'Second', 'Third','Fourth','Fifth','Sixth','Seventh', 'Eight', 'Ninth','Tenth','Eleventh', 'Twelveth']

        try:
            if self.index and 1 <= self.index <= len(cycles):
                self.name = f"{cycles[self.index - 1]} Semester"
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
    school_class = models.ForeignKey(SchoolClass, on_delete=models.CASCADE, related_name="promotion_from")
    next_class = models.ForeignKey(SchoolClass, on_delete=models.CASCADE, related_name="promotion_to")
    criteria = models.CharField(max_length=10, choices=CRITERIA_CHOICES, default=AUTO)
    min_average = models.DecimalField(max_digits=6, decimal_places=2, null=True, blank=True, help_text="Optional per-rule threshold")

    class Meta:
        db_table = 'promotion_rules'

    def __str__(self):
        return f"{self.school.name}: {self.school_class.name} -> {self.next_class.name} ({self.criteria})"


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
    #     if self.name == 'Standard':
    #         self.price=5000
    #     super(JoinRequest,self).save()

    def delete(self,*args,**kwargs):
        self.is_deleted = True
        super(TeacherInvite,self).save()


class StudentInvite(models.Model):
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
    invited_by = models.ForeignKey(User,on_delete=models.CASCADE,null=True,blank=False,related_name='invited_by_user')
    class Meta:
        
        db_table = 'student_invites'


    def __str__(self):
        return self.email + ' '+ str(self.school.name)

    # def save(self,*args,**kwargs):
    #     if self.name == 'Standard':
    #         self.price=5000
    #     super(JoinRequest,self).save()

    def delete(self,*args,**kwargs):
        self.is_deleted = True
        super(StudentInvite,self).save()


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



class StudentClassProfile(models.Model):
    id = models.CharField(
        primary_key=True,
        max_length=50,
        default=generate_custom_id,
        editable=False,
    )
    user = models.ForeignKey(User, models.CASCADE, default='',related_name='student_class_profile')
    school = models.ForeignKey(School,models.CASCADE,null=True, default=None, blank=True,)
    school_class = models.ForeignKey(SchoolClass,models.CASCADE,null=True, default=None, blank=True,)
    date_time_added = models.DateTimeField(auto_now=True,null=True, blank=True)
    campus = models.ForeignKey(Campus,on_delete=models.CASCADE,  blank=True, null=True, default=None)
    department = models.ForeignKey(Department,on_delete=models.CASCADE,null=True,  blank=True, default=None)
    is_current = models.BooleanField(default=False)
    is_graduated = models.BooleanField(default=False)
    awaiting_acceptance = models.BooleanField(default=False)
    is_deleted = models.BooleanField(default=False)
    modules_completed = models.ManyToManyField(Module, default=None, blank=True)
    score = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    percentage_progress = models.PositiveIntegerField(default=0)
    
    class Meta:
        
        db_table = 'student_class_profiles'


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
    # def delete(self,*args,**kwargs):
    #     self.is_deleted = True
    #     super(StudentClassProfile,self).save()

