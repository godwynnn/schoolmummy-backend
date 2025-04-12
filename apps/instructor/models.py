from django.db import models
from apps.academy.models import Campus, Courses, DaysPerWeek,Section
from apps.authentication.models import User

# Create your models here.



class Teacher(models.Model):
    id = models.BigAutoField(primary_key=True)
    user = models.ForeignKey(User, models.CASCADE, default='', blank=True, null=True)
    course = models.ForeignKey(Courses, models.SET_NULL, default='', blank=True, null=True)
    days = models.ForeignKey(DaysPerWeek, models.SET_NULL, default='', blank=True, null=True)
    is_employed = models.BooleanField(default=False)
    date_time_added = models.DateTimeField(auto_now_add=True,null=True, blank=True)
    cv = models.FileField(default='',blank=True)
    appraisal_video_link = models.TextField(default='',max_length=1000,blank=True)
    section = models.ForeignKey(Section, on_delete=models.SET_NULL,null=True, default='')
    campus = models.ForeignKey(Campus, on_delete=models.SET_NULL,null=True, default='')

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
