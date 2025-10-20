import threading
from apps.email.models import ScheduledEmail
from apps.email.email_sender import sendmail
from .models import *
from dateutil.relativedelta import *
from .threads import TaskRunner
from django.template.loader import render_to_string
from django.contrib.auth.models import User
from django.core.exceptions import ObjectDoesNotExist
import calendar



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


