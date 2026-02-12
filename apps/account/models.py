import random
from django.db import models
from django.db import models
from apps.academy.models import Subject
from apps.authentication.models import User
from apps.utils.uuid_generator import generate_custom_id
from django.core.exceptions import ObjectDoesNotExist




class Plan(models.Model):
    id = models.CharField(
        primary_key=True,
        max_length=50,
        default=generate_custom_id,
        editable=False,
    )
    
    user=models.ForeignKey(User,on_delete=models.CASCADE,null=True,blank=False)
    name = models.CharField(default='',max_length=50)
    date_time_added = models.DateTimeField(auto_now=True)
    is_active = models.BooleanField(default=True)
    is_expired = models.BooleanField(default=False)
    price = models.FloatField(default=0)

    class Meta:
        
        db_table = 'plan'


    def __str__(self):
        return self.user.get_full_name() + ' '+ str(self.name)

    def save(self,*args,**kwargs):
        if self.name.lower() == 'studentlite':
            self.price=3000
        elif self.name.lower() == 'family':
            self.price=2000
        elif self.name.lower() == 'businessgo':
            self.price=11000
        # elif self.name.lower() == 'businessplus':
        #     self.price=15000
        elif self.name.lower() == 'premium':
            self.price=25000
        super(Plan,self).save()


class ProfessionalProfile(models.Model): 
    id = models.CharField( primary_key=True, max_length=50, default=generate_custom_id, editable=False, ) 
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
    hourly_rate=models.IntegerField(default=0,null=True,blank=True)
    is_deleted = models.BooleanField(default=False) 
    is_visible = models.BooleanField(default=False) 
    
    class Meta: 
        db_table = 'professional_profile' 
        
    def __str__(self): 
        try: 
            return f"{self.user.first_name} {self.user.last_name}" 
        except Exception: return str(self.id) 
        # def save(self,*args,**kwargs): # subjects = self.subjects # self.subjects.set(subjects.all()) # super(Teacher,self).save()

    def save(self,*args, **kwargs):
        if not self.username:
            while True:
                username = f'{self.user.first_name+self.user.last_name }{round(random.random()*9999)}'.lower()
                try:
                    ProfessionalProfile.objects.get(username= username)
                except ObjectDoesNotExist:
                    self.username = username
                    break
        super(ProfessionalProfile,self).save(*args, **kwargs)