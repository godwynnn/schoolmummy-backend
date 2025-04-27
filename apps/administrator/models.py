from django.db import models
from apps.academy.models import School
from apps.authentication.models import User
from apps.pay.models import Payments

# Create your models here.

class AdminPlan(models.Model):
    id = models.BigAutoField(primary_key=True)
    name = models.CharField(default='',max_length=50)
    price = models.FloatField(default='')
    class Meta:
        
        db_table = 'adminplans'

    def __str__(self):
        try:
            return f"{self.name}"
        except Exception:
            return str(self.id)

    # def save(self,*args,**kwargs):
    #     try:
    #         self.payment_ref=self.payment.payment_ref
    #     except Exception:
    #         pass

    #     super(Applications,self).save()




class Administrator(models.Model):
    id = models.BigAutoField(primary_key=True)
    user = models.ForeignKey(User, models.CASCADE, default='', blank=True, null=True)
    date_time_added = models.DateTimeField(auto_now_add=True,null=True, blank=True)
    section = models.ForeignKey(School, on_delete=models.SET_NULL,null=True, default='')
    plan_is_expired = models.BooleanField(default=False)

    class Meta:
        
        db_table = 'administrators'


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



class ChosenPlan(models.Model):
    user=models.ForeignKey(User,on_delete=models.SET_NULL,null=True,blank=False)
    name = models.CharField(default='',max_length=50)
    date_time_added = models.DateTimeField(auto_now_add=True)
    is_active = models.BooleanField(default=True)
    is_expired = models.BooleanField(default=False)
    price = models.FloatField(default=0)

    class Meta:
        
        db_table = 'chosenplan'


    def __str__(self):
        return self.user.get_full_name() + ' '+ str(self.name)

    def save(self,*args,**kwargs):
        if self.name == 'Premium':
            self.price=5000
        super(ChosenPlan,self).save()


   