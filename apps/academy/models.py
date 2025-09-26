from datetime import datetime
from django.core.exceptions import ObjectDoesNotExist
from random import random
from django.db import models
from tinymce.models import HTMLField
from apps.authentication.models import User
from django.contrib import messages

from apps.utils.files import upload_school_file, upload_user_avatar
from apps.utils.uuid_generator import generate_custom_id



class Sessions(models.Model):
    id = models.CharField(
        primary_key=True,
        max_length=50,
        default=generate_custom_id,
        editable=False,
    )
    
    month = models.CharField(default='',blank=True,max_length=20)
    start_date = models.DateField(default=datetime.now, blank=True)
    end_date = models.DateField(default=datetime.now,blank=True)
    foundation_start_date = models.DateField(default=datetime.now,blank=True)
    foundation_end_date = models.DateField(default=datetime.now,blank=True)
    tuition_fee = models.IntegerField(default=0)
    name = models.CharField(max_length=200,default='',blank=True)
    start_year = models.IntegerField(default=0)
    end_year = models.IntegerField(default=0)
    is_current = models.BooleanField(default=False)
    is_past = models.BooleanField(default=False)


    class Meta:
        db_table = 'sessions'


    def __str__(self):
        return f'{self.name}'
    
    def save(self, *args,**kwargs):
        self.name = f'{self.start_year}/{self.end_year}'
        if datetime.now().month >= 9 and self.start_year == datetime.now().year:
            past_sessions = Sessions.objects.filter(is_current=True).update(is_current = False)
            self.is_current = True
        if self.end_year < datetime.now().year:
            self.is_past = True
        super(Sessions,self).save( *args,**kwargs)

        
class Section(models.Model):
    id = models.CharField(
        primary_key=True,
        max_length=50,
        default=generate_custom_id,
        editable=False,
    )
    
    name = models.CharField(max_length=200,default='',blank=False)
    index = models.IntegerField(default=0)

    def __str__(self) -> str:
        return self.name
    

    def save(self, *args,**kwargs):
        super(Section,self).save( *args,**kwargs)



    
class Class(models.Model):
    id = models.CharField(
        primary_key=True,
        max_length=50,
        default=generate_custom_id,
        editable=False,
    )
    
    # name = models.CharField(default='',max_length=50,blank=True)
    index = models.IntegerField(default=0)
    section = models.ForeignKey(Section, on_delete=models.SET_NULL,null=True, default=None,blank=True)
    subjects_taken = models.IntegerField(default=0)

    # def save(self, *args,**kwargs):
    #     self.name = f'{self.section.name} {self.index}'
    #     super(Class,self).save( *args,**kwargs)


    def __str__(self) -> str:
        return f'{self.section.name} {self.index}'

class Term(models.Model):
    id = models.CharField(
        primary_key=True,
        max_length=50,
        default=generate_custom_id,
        editable=False,
    )
    
    name = models.CharField(default='',max_length=200,blank=True)
    session = models.ForeignKey(Sessions,on_delete=models.CASCADE,blank=True, default='')
    index = models.IntegerField(default=0)
    start_date = models.DateField(default=datetime.now, blank=True)
    end_date = models.DateField(default=datetime.now,blank=True)
    is_current = models.BooleanField(default=False)
    is_past = models.BooleanField(default=False)

    def __str__(self) -> str:
        return f"{self.session.name} {self.name}"

    def save(self, *args,**kwargs):
        terms = ['First','Second','Third']
        self.name = f"{terms[self.index-1]} Term"
        super(Term,self).save( *args,**kwargs)

class Subject(models.Model):
    id = models.CharField(
        primary_key=True,
        max_length=50,
        default=generate_custom_id,
        editable=False,
    )
    
    name = models.CharField(default='',max_length=200,blank=True)

    def __str__(self) -> str:
        return self.name



class School(models.Model):
    id = models.CharField(
        primary_key=True,
        max_length=50,
        default=generate_custom_id,
        editable=False,
    )
    
    user = models.ForeignKey(User,on_delete=models.CASCADE,null=True,blank=True)
    name = models.CharField(default='',max_length=200,blank=True)
    location = models.CharField(default='',max_length=500,blank=True)
    motto = models.CharField(default='',max_length=500,blank=True)
    school_id = models.CharField(default='',max_length=200,blank=True)
    logo = models.ImageField(upload_to=upload_school_file, blank=True, null=True)
    signature = models.ImageField(upload_to=upload_school_file, blank=True, null=True)
    sections = models.ManyToManyField(Section, default='',blank=True)
    mode = models.CharField(default='',max_length=200,blank=True)
    gender = models.CharField(default='',max_length=200,blank=True)
    require_report_pin = models.BooleanField(default=False)
    is_deleted =  models.BooleanField(default=False)
    def __str__(self) -> str:
        return self.name
    


class Campus(models.Model):
    id = models.CharField(
        primary_key=True,
        max_length=50,
        default=generate_custom_id,
        editable=False,
    )
    
    school = models.ForeignKey(School,on_delete=models.CASCADE,null = True)
    name = models.CharField(default='',max_length=200,blank=True)
    address = models.CharField(default='',max_length=500,blank=True)
    longitude = models.CharField(default='',max_length=20,blank=True)
    latitude = models.CharField(default='',max_length=20,blank=True)
    campus_id = models.CharField(default='',max_length=200,blank=True)
    photo = models.ImageField(upload_to=upload_school_file, blank=True, null=True)
    sections = models.ManyToManyField(Section, default='',max_length=200,blank=True)
    mode = models.CharField(default='',max_length=200,blank=True)
    gender = models.CharField(default='',max_length=200,blank=True)
    admins = models.ManyToManyField(User,blank=True, default='')
    attendace_mode = models.CharField(max_length=20,blank=True,default='',choices=(('gr_code','qr_code'),('location','location')))
    is_deleted =  models.BooleanField(default=False)

    def __str__(self) -> str:
        return self.name


    def save(self, *args,**kwargs):
        try:
            # if not self.school:
            #     school = School.objects.first()
            #     if school:
            #         self.school= school
            if not self.campus_id:
                if self.school:
                    school_initials = ''
                    school_name_words = self.school.name.split(' ')
                    for word in school_name_words:
                        school_initials+=word[0].upper()
                    self.campus_id = f'{school_initials}{self.name[0].upper()}{Campus.objects.all().count()+1}{datetime.now().year}'
        except Exception as e:
            pass
        super(Campus,self).save(*args,**kwargs)



class Categories(models.Model):
    id = models.CharField(
        primary_key=True,
        max_length=50,
        default=generate_custom_id,
        editable=False,
    )
    
    
    name = models.CharField(max_length=50, default='',)
    icon_group = models.CharField(max_length=100, default='',)
    student_count = models.IntegerField(blank=True, null=True)
    is_top = models.BooleanField(blank=True,default=False)
    icon_name = models.CharField(max_length=50, default='',)
    short_description = models.TextField(max_length=200, default='',)
    full_description = HTMLField(default='',blank=True)

    class Meta:
        
        db_table = 'categories'

    def __str__(self):
        return f"{self.name}"


class Levels(models.Model):
    id = models.CharField(
        primary_key=True,
        max_length=50,
        default=generate_custom_id,
        editable=False,
    )
    
    
    name = models.CharField(max_length=100, default='',)
    duration = models.CharField(max_length=200,  default='',)
    price = models.IntegerField(blank=True, null=True)
    number = models.IntegerField(blank=True, null=True)
    class Meta:
        db_table = 'levels'



    def __str__(self):
        return f'{self.name}'






class DaysPerWeek(models.Model):
    id = models.CharField(
        primary_key=True,
        max_length=50,
        default=generate_custom_id,
        editable=False,
    )
    
    days = models.CharField(default='',blank=True,max_length=100)
    time = models.CharField(default='',blank=True,max_length=100)

    class Meta:
        
        db_table = 'daysperweek'


    def __str__(self):
        return self.days


class Courses(models.Model):
    id = models.CharField(
        primary_key=True,
        max_length=50,
        default=generate_custom_id,
        editable=False,
    )
    
    
    name = models.CharField(max_length=100, default='',)
    is_foundation = models.BooleanField(blank=True,default=False)
    full_description = HTMLField()
    duration = models.CharField(max_length=200,  default='',)
    price = models.FloatField(blank=True, default=0)
    levels = models.ManyToManyField(Levels, default='', blank=True,)
    rating = models.IntegerField(blank=True,default=5)
    date_time_added = models.DateTimeField(auto_now_add=True)
    view_count = models.IntegerField(blank=True, default=5 )
    course_id = models.CharField(max_length=100, default='',blank=True, )
    course_code= models.CharField(max_length=100, default='',blank=True, )
    student_count = models.IntegerField(blank=True, default=0)
    short_description = models.TextField(max_length=300, default='',)
    categories = models.ManyToManyField(Categories, default='', blank=True,)
    review_count = models.IntegerField(blank=True, null=True)

    class Meta:
        
        db_table = 'courses'



    def __str__(self):
        return f"{self.name}"


    def save(self,*args, **kwargs):
        if not self.course_id:
            exist = True
            while exist:
                nums = '0123456789'
                tempnums = ''
                for num in range(0,len(nums)):
                    tempnums +=nums[round((random()-0.5)*len(nums))]
                temporary_id = tempnums[0:5]
                course_id = 'A'+temporary_id

                try:                
                    Courses.objects.get(course_id=course_id)

                except ObjectDoesNotExist:
                    self.course_id=course_id
                    exist = False
                    break
        super(Courses,self).save()


class Modulequestions(models.Model):
    id = models.CharField(
        primary_key=True,
        max_length=50,
        default=generate_custom_id,
        editable=False,
    )
    
    
    text = models.CharField(max_length=50, default='',)
    duration = models.IntegerField(blank=True, null=True)
    url_1 = models.TextField()
    url_2 = models.TextField()
    url_3 = models.TextField()
    url_4 = models.TextField()
    url_5 = models.TextField()
    module = models.ForeignKey('Modules',on_delete= models.DO_NOTHING,default='',)

    class Meta:
        
        db_table = 'modulequestions'

    def __str__(self):
        return f"{self.module} {self.text}"


class Modules(models.Model):
    id = models.CharField(
        primary_key=True,
        max_length=50,
        default=generate_custom_id,
        editable=False,
    )
    
    
    subject = models.CharField(max_length=50, default='',)
    duration_hour = models.IntegerField(blank=True, null=True)
    duration_minutes = models.IntegerField(blank=True, null=True)
    course = models.ForeignKey(Courses, on_delete= models.DO_NOTHING,default='', blank=True, null=True)
    index = models.IntegerField(default=0)
    level = models.ForeignKey(Levels, on_delete= models.DO_NOTHING,default='', blank=True, null=True)

    class Meta:
        
        db_table = 'modules'


    def __str__(self):
        return f"{self.course.name} {self.subject}"



class Topicquestions(models.Model):
    id = models.CharField(
        primary_key=True,
        max_length=50,
        default=generate_custom_id,
        editable=False,
    )
    
    
    text = models.CharField(max_length=50, default='',)
    duration = models.IntegerField(blank=True, null=True)
    url_1 = models.TextField()
    url_2 = models.TextField()
    url_3 = models.TextField()
    url_4 = models.TextField()
    url_5 = models.TextField()
    topic = models.ForeignKey('Topics', on_delete= models.DO_NOTHING,default='',)

    class Meta:
        
        db_table = 'topicquestions'


class Topics(models.Model):
    id = models.CharField(
        primary_key=True,
        max_length=50,
        default=generate_custom_id,
        editable=False,
    )
    
    
    title = models.CharField(max_length=50, default='',)
    duration = models.IntegerField(blank=True, null=True)
    # module = models.ForeignKey(Modules, on_delete=models.DO_NOTHING,default='',null=True,blank=True)
    index = models.IntegerField(default=0)
    class Meta:
        
        db_table = 'topics'


    def __str__(self):
        return f"{self.title}"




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



class ProfessionalProfile(models.Model):
    id = models.CharField(
        primary_key=True,
        max_length=50,
        default=generate_custom_id,
        editable=False,
    )
    user = models.ForeignKey(User, models.CASCADE, default=None,)
    is_employed = models.BooleanField(default=False)
    date_time_added = models.DateTimeField(auto_now_add=True,null=True, blank=True)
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
        
        db_table = 'professional_profile'


    def __str__(self):
        try:
            return f"{self.user.first_name} {self.user.last_name}"
        except Exception:
            return str(self.id)

    # def save(self,*args,**kwargs):
    #     subjects = self.subjects
    #     self.subjects.set(subjects.all())
    #     super(Teacher,self).save()



class Feedback(models.Model):
    # FEEDBACK_TYPES = [
    #     ("idea", "Idea 💡"),
    #     ("bug", "Bug 🐛"),
    #     ("thought", "Thought 💭"),
    # ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="feedbacks")
    # feedback_type = models.CharField(max_length=20, choices=FEEDBACK_TYPES, default="thought")
    message = models.TextField()
    date_time_added = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user.first_name} - {self.message}"