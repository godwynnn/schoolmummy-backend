import calendar
import secrets
import string
import threading
from apps.administrator.models import Administrator, ChosenPlan
from apps.email.models import ApprovalCode, Email, ScheduledEmail, get_all_receivers
from apps.academy.models import Class, Sessions, Term
from apps.email.email_sender import sendmail
from apps.pay.models import MonthlySubscription, Payments
from .models import *
from dateutil.relativedelta import *
from .threads import TaskRunner
from decouple import config
from paystackapi.paystack import Paystack
from decouple import config
import datetime
from django.template.loader import render_to_string
from django.contrib.auth.models import User
from django.core.exceptions import ObjectDoesNotExist
from django.utils import timezone
from django.db.models import Q
from paystackapi.transaction import Transaction

BLUEMAX_ACADEMY_TEXT = "Bluemax Academy"



ENV = config("ENV")    

if ENV == 'dev':
    PAYSTACK_PUBLIC_KEY = config("PAYSTACK_TEST_PUBLIC_KEY")
    PAYSTACK_SECRET_KEY = config("PAYSTACK_TEST_SECRET_KEY")

elif ENV == 'prod':
    PAYSTACK_PUBLIC_KEY = config("PAYSTACK_PUBLIC_KEY")
    PAYSTACK_SECRET_KEY = config("PAYSTACK_SECRET_KEY")


paystack = Paystack(secret_key=PAYSTACK_SECRET_KEY)



class CreateSession():
    def __init__(self,**kwargs) -> None:

        TaskRunner(self.task).start()
            

    def task(self,**kwargs):
        if datetime.datetime.now().month>=7:
            session = Sessions.objects.get_or_create(start_year=datetime.datetime.now().year,end_year=datetime.datetime.now().year+1)
        else:
            session = Sessions.objects.get_or_create(start_year=datetime.datetime.now().year-1,end_year=datetime.datetime.now().year)


class CreateTerm():
    def __init__(self,**kwargs) -> None:

        TaskRunner(self.task).start()
            

    def task(self,**kwargs):
        sessions = Sessions.objects.filter(is_past=False)
        for session in sessions:
            first_term = Term.objects.get_or_create(session=session,index=1)
            second_term = Term.objects.get_or_create(session=session,index=2)
            third_term = Term.objects.get_or_create(session=session,index=3)


class UpdateTerms():
    def __init__(self,**kwargs) -> None:

        TaskRunner(self.task).start()
            

    def task(self,**kwargs):
        terms = Term.objects.filter(is_past= False)
        for term in terms:
            
            if term.index == 1:
                if datetime.datetime.now().month >= 8 and term.session.start_year == datetime.datetime.now().year:
                    term.is_current = True
                    term.save()                
                    terms.exclude(id=term.pk).update(is_current=False)
                elif term.session.start_year < datetime.datetime.now().year:
                    term.is_past = True
                    term.is_current = False
                    term.save()

            elif term.index == 2:
                if datetime.datetime.now().month < 4 and term.session.end_year == datetime.datetime.now().year:
                    term.is_current = True
                    term.save()     
                    terms.exclude(id=term.pk).update(is_current=False)
                elif datetime.datetime.now().month > 3 and term.session.start_year < datetime.datetime.now().year:
                    term.is_past = True
                    term.is_current = False
                    term.save()
            elif term.index == 3:
                if datetime.datetime.now().month >= 4 and datetime.datetime.now().month < 8 and term.session.end_year == datetime.datetime.now().year:
                    term.is_current = True
                    term.save()     
                    terms.exclude(id=term.pk).update(is_current=False)    
                elif datetime.datetime.now().month > 7 and term.session.end_year == datetime.datetime.now().year:
                    term.is_past = True
                    term.is_current = False
                    term.save()  

class SetCurrentSession():
    def __init__(self,**kwargs) -> None:

        TaskRunner(self.task).start()
            

    def task(self,**kwargs):
        sessions = Sessions.objects.filter(is_past = False)
        for session in sessions:
            session.save()

           



class SendScheduledEmail():
    def __init__(self) -> None:
        self.scheduled_emails = ScheduledEmail.objects.filter(is_completed=False,)
        # print('checking now')

        for scheduled_email in self.scheduled_emails:
            try:
                paid_subscription = Emailsubscription.objects.get(scheduled_email = scheduled_email,payment__is_paid = True)
                TaskRunner(self.task,scheduled_email=scheduled_email).start()
            except ObjectDoesNotExist as e:
                    continue

    def task(self,scheduled_email:ScheduledEmail=None,**kwargs,):
        email = scheduled_email.email
        receiver_emails = scheduled_email.other_email_addresses.split(',')
        pending_ids = scheduled_email.pending_ids.split(',')

        if not email.is_personalized:
            message = render_to_string('emails/template.html',email_context)
            for id in pending_ids:
                user = User.objects.get(pk=id)
                receiver_emails.append(user.email)
            threading.Thread(sendmail,args=(receiver_emails[:500], message, message, email.subject)).start()
        else:
            if pending_ids:
                file_name = email.subject.lower().strip().replace(' ','_')
                template_path = f'ads_email/templates/emails/{file_name}.html'
                email_template = open(template_path, 'w')
                email_template.write("{% autoescape off %}")
                email_template.write(email.message)
                email_template.write("{% endautoescape %}")
                email_template.close() 
                if ENV == 'production':
                    limit = 500
                elif ENV == 'development':
                    limit = 0
                batch_sent = 0
                for user_id in pending_ids:
                    if batch_sent <= limit:
                        if user_id not in scheduled_email.successful_ids_array.split(','): 
                            user = User.objects.get(pk=user_id)                                
                            email_context = {}
                            email_context['user'] = user
                            message = render_to_string(f'emails/{file_name}.html',email_context)                    
                            threading.Thread(sendmail,args=(receiver_emails, message, message, email.subject)).start()
                            batch_sent+=1



class CreateAdminMonthlySubscriptions:
    def __init__(self) -> None:
       
        TaskRunner(self.task).start()
            
    def task(self,**kwargs):
        admins = Administrator.objects.all()
        for admin in admins:
            plan = ChosenPlan.objects.filter(user=admin.user).order_by('date_time_added').last()
            if plan:
                if plan.name == 'Free':
                    continue
                elif plan.name == 'Premium':
                    start_date = plan.date_time_added.date()
                    expiry_date = start_date + relativedelta(months=+1)
                    subscription_upto_date = False
                    while not subscription_upto_date:
                        future_subscriptions = MonthlySubscription.objects.filter(user=admin.user,
                                expiry_date__gt = timezone.now().date()).count()
                        if future_subscriptions > 0:
                            subscription_upto_date= True
                        else:

                            existing_subscriptions = MonthlySubscription.objects.filter(user=admin.user, start_date=start_date,
                                expiry_date = expiry_date).count()
                            if existing_subscriptions > 0:
                                start_date = expiry_date
                                expiry_date = start_date + relativedelta(months=+1)                            
                                payment = Payments.objects.create(user = admin.user, amount=plan.price,
                                                                  purpose = f'{calendar.month_name[start_date.month]} {start_date.year}, {plan.name} Subscription')
                                MonthlySubscription.objects.create(user=admin.user, payment=payment, start_date = start_date,
                                            expiry_date =expiry_date) 
                            else:
                                payment = Payments.objects.create(user = admin.user, amount=plan.price,purpose = f'{calendar.month_name[start_date.month]} {start_date.year}, {plan.name} Subscription')
                                MonthlySubscription.objects.create(user=admin.user, payment=payment, start_date = start_date,
                                            expiry_date =expiry_date) 


class UpdateAdminPremiumStatus:
    def __init__(self) -> None:
       
        TaskRunner(self.task).start()
            
    def task(self,**kwargs):
        admins = Administrator.objects.all()
        for admin in admins:
            plan = ChosenPlan.objects.filter(user=admin.user).order_by('date_time_added').last()
            if plan:
                if plan.name == 'Free':
                    continue
                elif plan.name == 'Premium':
                    unpaid_subscriptions = MonthlySubscription.objects.filter(user=admin.user,payment__is_paid=False, expiry_date__lt=timezone.now().date() ).count()
                    if unpaid_subscriptions > 0:
                        plan.is_expired=True
                        plan.save()
                    else:
                        plan.is_expired = False
                        plan.save()