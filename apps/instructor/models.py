from django.db import models
from apps.academy.models import Campus, Class, Courses, DaysPerWeek, School,Section
from apps.authentication.models import User

# Create your models here.



class Teacher(models.Model):
    id = models.BigAutoField(primary_key=True)
    user = models.ForeignKey(User, models.CASCADE, default='', blank=True, null=True)
    school = models.ForeignKey(School, models.SET_NULL, default='', blank=True, null=True)
    course = models.ForeignKey(Courses, models.SET_NULL, default='', blank=True, null=True)
    days = models.ForeignKey(DaysPerWeek, models.SET_NULL, default='', blank=True, null=True)
    is_employed = models.BooleanField(default=False)
    date_time_added = models.DateTimeField(auto_now_add=True,null=True, blank=True)
    cv = models.FileField(default='',blank=True)
    appraisal_video_link = models.TextField(default='',max_length=1000,blank=True)
    section = models.ForeignKey(Section, on_delete=models.SET_NULL,null=True, default='')
    campus = models.ForeignKey(Campus, on_delete=models.SET_NULL,null=True, default='')
    subjects = models.CharField(default='',max_length=200,blank=True)
    classes = models.ManyToManyField(Class,default='',blank=True)
    class Meta:
        
        db_table = 'teachers'


    def __str__(self):
        try:
            return f"{self.user.first_name} {self.user.last_name}"
        except Exception:
            return str(self.id)

    # def save(self,*args,**kwargs):
    #     try:
    #         self.payment_ref=self.payment.payment_ref
    #     except Exception:
    #         pass

    #     super(Applications,self).save()



class JoinRequest(models.Model):
    user=models.ForeignKey(User,on_delete=models.CASCADE,null=True,blank=False)
    school=models.ForeignKey(School,on_delete=models.CASCADE,null=True,blank=False)
    date_time_added = models.DateTimeField(auto_now_add=True)
    is_accepted = models.BooleanField(default=False)
    is_rejected = models.BooleanField(default=False)

    class Meta:
        
        db_table = 'joinrequests'


    def __str__(self):
        return self.user.get_full_name() + ' '+ str(self.school.name)

    # def save(self,*args,**kwargs):
    #     if self.name == 'Premium':
    #         self.price=5000
    #     super(JoinRequest,self).save()