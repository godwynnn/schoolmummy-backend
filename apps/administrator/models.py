from django.db import models
from apps.authentication.models import User
from apps.utils.uuid_generator import generate_custom_id

# Create your models here.

class AdminPlan(models.Model):
    id = models.CharField(
        primary_key=True,
        max_length=50,
        default=generate_custom_id,
        editable=False,
    )
    
    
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
    id = models.CharField(
        primary_key=True,
        max_length=50,
        default=generate_custom_id,
        editable=False,
    )
    user = models.ForeignKey(User, models.CASCADE, default='')
    date_time_added = models.DateTimeField(auto_now=True,null=True, blank=True)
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


   
