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
    current_plan = models.ForeignKey(AdminPlan,on_delete=models.SET_NULL,null=True,blank=True)
    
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



class PlanPayment(models.Model):
    user=models.ForeignKey(User,on_delete=models.SET_NULL,null=True,blank=False)
    amount = models.IntegerField(default=0,blank=True)
    payment_ref = models.CharField(max_length=100,default='',blank=True,)
    date_time_added = models.DateTimeField(auto_now_add=True)
    is_deleted = models.BooleanField(default=False)
    comment = models.CharField(default='No Comment',max_length=500,blank=True)
    currency = models.CharField(default='',max_length=10,blank=True)
    payment = models.ForeignKey(Payments,on_delete=models.SET_NULL,null=True,blank=True)
    is_paid = models.BooleanField(default=False)


    class Meta:
        
        db_table = 'planpayments'


    def __str__(self):
        return self.payment_ref + ' '+ str(self.amount)

    def save(self,*args, **kwargs):
        if not self.payment_ref:
            exist = True
            while exist:
                payment_ref = get_random_string(50)
                try:                
                    PartnerCommisions.objects.get(payment_ref=payment_ref)

                except ObjectDoesNotExist:
                    self.payment_ref=payment_ref
                    exist = False
                    break
        super(PartnerCommisions,self).save()
