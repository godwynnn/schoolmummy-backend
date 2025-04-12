import secrets
import string
import threading
from apps.ads.ads_core.models import Website,HostingInvoice
from apps.ads.ads_email.models import ApprovalCode, Email, EmailInvoice, ScheduledEmail, get_all_receivers
from apps.ads.ads_pay.models import AdsPayments
from apps.utils.email_sender import sendmail
from .models import *
from dateutil.relativedelta import *
from .threads import TaskRunner
from decouple import config
from paystackapi.paystack import Paystack
from decouple import config
import datetime
from django.template.loader import render_to_string
from django.contrib.auth.models import User
from django.core.exceptions import ObjectDoesNotExist, MultipleObjectsReturned
from django.utils import timezone
from apps.ads.ads_email.email import Util
from django.db.models import Q
from paystackapi.transaction import Transaction

BLUEMAX_ACADEMY_TEXT = "Bluemax Academy"



ENV = config("ENV")    

if ENV == 'development':
    ADS_PAYSTACK_PUBLIC_KEY = config("ADS_PAYSTACK_TEST_PUBLIC_KEY")
    ADS_PAYSTACK_SECRET_KEY = config("ADS_PAYSTACK_TEST_SECRET_KEY")

elif ENV == 'production':
    ADS_PAYSTACK_PUBLIC_KEY = config("ADS_PAYSTACK_PUBLIC_KEY")
    ADS_PAYSTACK_SECRET_KEY = config("ADS_PAYSTACK_SECRET_KEY")


paystack = Paystack(secret_key=ADS_PAYSTACK_SECRET_KEY)


class ConfirmPayment():
    
    def __init__(self) -> None:
        payments = AdsPayments.objects.filter(status='pending',is_clicked = True)

        for payment in payments:   
            TaskRunner(self.task,payment=payment).start()                

    def task(self,**kwargs):
        payment = kwargs['payment']

        try:
            verification_response = Transaction.verify(
                reference=payment.payment_id)
            if verification_response['data']['status'] == 'success':
                payment.approved = True
                payment.status = 'success'
                payment.is_paid=True
                payment.payment_ref = payment.payment_id
                payment.date_time_paid = datetime.datetime.now()
                payment.date_time_approved = datetime.datetime.now()
                payment.save()
                website = Website.objects.first()
                try:
                    invoice = HostingInvoice.objects.get(payment=payment)
                    Util.send_hosting_payment_receipt(website,invoice)
                    invoice.receipt_sent = True
                    invoice.save()
                except ObjectDoesNotExist:
                    pass
            else:
                payment.status = verification_response['data']['status']
                payment.save()
        except Exception:
            pass



# class ActivateHostingInvoice():

#     def __init__(self) -> None:
#         self.subscriptions = HostingInvoice.objects.filter(is_active=False,
#             payment__is_paid=True,expiry_date__gte = datetime.datetime.now().date())
#         for subscription in self.subscriptions:
#             self.subscription=subscription
            
#             TaskRunner(self.task,subscription=subscription).start()

#     def task(self,**kwargs):
#         subscription  = self.subscription
#         subscription.is_active = True
#         subscription.is_expired = False
#         subscription.is_used = True
#         subscription.save()
#         # if not subscription.invoice_notification_sent:
#         #     Util.send_paid_subscription_receipt(subscription)
#         #     subscription.invoice_notification_sent = True
#         #     subscription.save()




# class CreateRechargeSubscriptions():

    
#     def __init__(self) -> Websites:
        
#         self.websites = Websites.objects.filter(payment_plan = 'recharge',is_completed=True,is_launched=True)
#         for website in self.websites:
#             self.website=website
            
#             TaskRunner(self.task,website=website).start()
            
    
#     def task(self,**kwargs):
#             website = self.website
#             if website.website_category == 'business':
#                 amount = 2000
#             elif website.website_category == 'ecommerce':
#                 amount = 4000
#             elif website.website_category == 'blog':
#                 amount = 3000
#             try:
#                 subscription = RechargeSubscriptions.objects.get(start_date__gte = website.launch_date.date(),
#                         expiry_date__lte = website.launch_date.date() + relativedelta(months=+1))
#             except ObjectDoesNotExist:
#                 init_subscription = RechargeSubscriptions.objects.create(amount=amount,start_date= website.launch_date.date(),
#                         expiry_date = website.launch_date.date() + relativedelta(months=+1))
#             subscription_upto_date = False
#             while not subscription_upto_date:
#                 subscriptions = RechargeSubscriptions.objects.filter(project = website)
#                 for subscription in subscriptions:
#                     if subscription.expiry_date >= datetime.datetime.today().date():
#                         subscription_upto_date = True
#                         break
#                     try:
#                         subscription = RechargeSubscriptions.objects.get(start_date__gte = subscription.expiry_date,
#                                 expiry_date__lte = subscription.expiry_date + relativedelta(months=+1)) 
#                     except ObjectDoesNotExist:
#                         subscription = RechargeSubscriptions.objects.create(amount=amount, start_date = subscription.expiry_date,
#                                 expiry_date = subscription.expiry_date + relativedelta(months=+1)) 
#                         if subscription.expiry_date >= datetime.datetime.today().date():
#                             subscription_upto_date = True


# class ActivateRechargeSubscriptions:

#     def __init__(self) -> None:
#         self.subscriptions = RechargeSubscriptions.objects.filter(is_active= False,
#         payment__is_paid=True,expiry_date__gte = datetime.datetime.now().date())
#         for subscription in self.subscriptions:
#             self.subscription=subscription
#             TaskRunner(self.task,subscription=subscription).start()


#     def task(self):

#         subscription  = self.subscription
#         subscription.is_active = True
#         subscription.is_expired = False
#         subscription.is_used = True
#         subscription.save()


class DeactivateHostingInvoice():
    def __init__(self) -> None:
        invoices = HostingInvoice.objects.filter(expiry_date__lt = datetime.datetime.now().date(),is_active=True)
        for invoice in invoices:          
            TaskRunner(self.task,invoice=invoice).start()
   

    def task(self,**kwargs):
        invoice  = kwargs['invoice']
        invoice.is_active = False
        invoice.is_expired = True
        invoice.save()


class ActivateHostingInvoice():
    def __init__(self) -> None:
        invoices = HostingInvoice.objects.filter(expiry_date__gt = datetime.datetime.now().date(),is_active=False,payment__is_paid = True)
        for invoice in invoices:          
            TaskRunner(self.task,invoice=invoice).start()
   

    def task(self,**kwargs):
        invoice  = kwargs['invoice']
        invoice.is_active = True
        invoice.is_expired = False
        invoice.save()

# class DeactivateHostingInvoice():
    
#     def __init__(self) -> None:
#         self.subscriptions =  HostingInvoice.objects.filter(expiry_date__lt = datetime.datetime.now().date())
#         for subscription in self.subscriptions:
#             self.subscription=subscription
            
#             TaskRunner(self.task,subscription=subscription).start()

#     def task(self,**kwargs):
#         subscription = self.subscription
#         subscription.is_active=False
#         subscription.is_expired=True
#         subscription.save()




class NotifyClientHostingExpiry():
    
    def __init__(self) -> None:
        self.website = Website.objects.first()
        if self.website:
            invoices = list(HostingInvoice.objects.filter(is_active=True,expire_notification_count__lt=3))
            for invoice in invoices:
                if (invoice.expiry_date - timezone.now().date()).days < 5:
                    self.invoice = invoice
                    invoice.expire_notification_sent = True
                    invoice.expire_notification_count+=1
                    invoice.save()                    
                    TaskRunner(self.task,invoice=invoice).start()                


    def task(self,**kwargs):
        Util.send_hosting_expiry_notification(self.website,self.invoice)



class NotifyClientUnpaidHostingInvoice():
    
    def __init__(self) -> None:
        self.website = Website.objects.first()
        if self.website:
            invoices = list(HostingInvoice.objects.filter(~Q(payment__is_paid = True),unpaid_notification_count__lt=3))
            for invoice in invoices:   
                self.invoice = invoice
                invoice.unpaid_notification_sent = True
                invoice.unpaid_notification_count+=1
                invoice.save()                
                TaskRunner(self.task,invoice=invoice).start()                

    def task(self,**kwargs):
        Util.send_unpaid_hosting_invoice_notification(self.website,self.invoice)




class CreateEmailInvoice:
    def __init__(self) -> None:

        TaskRunner(self.task).start()
            
    def task(self,**kwargs):
        emails = Email.objects.all()
        for email in emails:
            scheduled_emails = list(ScheduledEmail.objects.filter(email=email))
            other_email_addresses, receiver_ids =get_all_receivers(email)
            untracked_other_email_addresses = []
            untracked_receivers_id = []
            for email_address in other_email_addresses:
                tracked_scheduled_email = list(filter(lambda x:email_address in x.other_email_addresses,scheduled_emails))
                if len(tracked_scheduled_email) > 0:
                    pass
                else:
                    untracked_other_email_addresses.append(email_address)
            for user_id in receiver_ids:
                tracked_scheduled_email = list(filter(lambda x:user_id in x.receiver_ids.split(','),scheduled_emails))
                if len(tracked_scheduled_email) > 0:
                    pass
                else:
                    untracked_receivers_id.append(user_id)
            if untracked_other_email_addresses or untracked_receivers_id:
                untracked_cost = len(untracked_other_email_addresses+untracked_receivers_id)* 0.0005
                scheduled_email = ScheduledEmail.objects.get_or_create(email=email,)[0]
                scheduled_email.other_email_addresses=','.join(untracked_other_email_addresses)
                scheduled_email.receiver_ids=','.join(untracked_receivers_id)
                scheduled_email.cost = untracked_cost
                scheduled_email.save()
                total_email_cost = len(other_email_addresses+receiver_ids)* 0.0005
                paid_email_invoices = EmailInvoice.objects.filter(scheduled_email__email = email,payment__is_paid = True)
                paid_amount = 0
                new_amount = 0
                for paid_email_invoice in paid_email_invoices:
                    paid_amount +=paid_email_invoice.payment.amount
                unpaid_email_invoices = list(EmailInvoice.objects.filter(~Q(payment__is_paid = True),scheduled_email__email = email))
                for invoice in unpaid_email_invoices:
                    if invoice.payment:
                        new_amount+=invoice.payment.amount
                        invoice.payment.delete()
                        invoice.delete()
                new_amount+=untracked_cost
                balance_amount = total_email_cost - paid_amount + new_amount
                if balance_amount < 1:
                    balance_amount = 1
                payment = AdsPayments.objects.create(amount=balance_amount,purpose=f'{email.subject} email payment')
                new_invoice = EmailInvoice.objects.create(scheduled_email = scheduled_email,amount = balance_amount,payment = payment)



class NotifyClientUnpaidEmailInvoice():
    
    def __init__(self) -> None:

        invoices = list(EmailInvoice.objects.filter(~Q(payment__is_paid = True),unpaid_notification_count__lt=3))
        for invoice in invoices:   
            self.invoice = invoice
            invoice.save()                
            TaskRunner(self.task,invoice=invoice).start()                

    def task(self,**kwargs):
        Util.send_unpaid_email_invoice_notification(self.invoice)



class DeactivateWebsite():
    
    def __init__(self) -> None:
        TaskRunner(self.task).start()


    def task(self, **kwargs):
        website = Website.objects.first()
        if website:
            deactivate = False
            unpaid_invoices = HostingInvoice.objects.filter(~Q(payment__is_paid = True),unpaid_notification_count__gt=2,start_date__lte = datetime.datetime.now().date()).exists()
            if unpaid_invoices:
                deactivate = True
            else:
                active_invoices = HostingInvoice.objects.filter(is_active = True).exists()
                if active_invoices:
                    deactivate = False
                else:
                    deactivate = True
            if deactivate:
                website.status = 'inactive'
                website.is_expired = True
                website.hosting_is_expired = True
                website.save()
                if website.inactive_notified:
                    pass
                else:
                    Util.send_website_inactive_notification(website)



class ActivateWebsite():
    def __init__(self,**kwargs) -> None:

        TaskRunner(self.task).start()
            

    def task(self,**kwargs):
        website = Website.objects.first()
        if not website.is_active:
            if website:
                unpaid_invoices = HostingInvoice.objects.filter(~Q(payment__is_paid = True)).exists()
                if unpaid_invoices:
                    pass
                else:
                    active_payments = HostingInvoice.objects.filter(payment__is_paid = True,expiry_date__gte = datetime.datetime.now().date()).exists()
                    if active_payments:
                        website.status = 'active'
                        website.is_expired=False
                        website.is_active = True
                        website.date_reactivated = datetime.datetime.now()
                        website.hosting_is_expired = True
                        website.save()
                        Util.send_website_reactivated_notification(website)
        




class CreateHostingInvoice:
    def __init__(self) -> None:

        TaskRunner(self.task).start()
            
    def task(self,**kwargs):
        website=Website.objects.first()
        if website:
            invoice_upto_date = False
            start_date = website.launch_date.date()
            expiry_date = start_date + relativedelta(months=+1)
            while not invoice_upto_date:
                future_invoices = list(HostingInvoice.objects.filter(expiry_date__gte = timezone.now().date()))
                if future_invoices:
                    future_invoices.sort(key=lambda x:x.expiry_date)
                    last_invoice = future_invoices[-1]
                    future_invoices_ahead = list(filter(lambda x:(x.expiry_date - timezone.now().date()).days > 5,future_invoices))
                    if future_invoices_ahead:
                        break
                    else:
                        payment = AdsPayments.objects.create(amount=website.hosting_amount)
                        invoice = HostingInvoice.objects.create(payment=payment, start_date = last_invoice.expiry_date,
                                expiry_date =last_invoice.expiry_date + relativedelta(months=+1)) 
                        payment.purpose =f'{invoice.start_date} Hosting'
                        payment.save()
                        break
                try:
                    invoice = HostingInvoice.objects.get(start_date__gte = start_date,
                            expiry_date__gte = expiry_date)
                except ObjectDoesNotExist:
                    payment = AdsPayments.objects.create(amount=website.hosting_amount)
                    invoice = HostingInvoice.objects.create(payment=payment, start_date = start_date,
                            expiry_date =expiry_date) 
                    payment.purpose =f'{invoice.start_date} Hosting'
                    payment.save()
                    start_date = invoice.expiry_date
                    expiry_date = start_date + relativedelta(months=+1)
   

class SendScheduledEmail():
    def __init__(self) -> None:
        self.scheduled_emails = ScheduledEmail.objects.filter(is_completed=False,)
        # print('checking now')

        for scheduled_email in self.scheduled_emails:
            try:
                paid_invoice = EmailInvoice.objects.get(scheduled_email = scheduled_email,payment__is_paid = True)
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
                print(pending_ids)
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
