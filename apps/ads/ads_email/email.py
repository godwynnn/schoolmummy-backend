from datetime import datetime
import smtplib
import threading

from django.conf import settings

from apps.ads.ads_auth.models import User
from apps.ads.ads_core.models import (
    HostingInvoice,
    Website
)
from apps.ads.ads_email.email_sender import sendmail
from django.template.loader import render_to_string

from decouple import config

from apps.ads.ads_email.models import EmailInvoice


class Util:

    @staticmethod
    def send_website_inactive_notification(website: Website):

        email = website.admin_email

        subject = "Website deactivated"
        message = render_to_string(
            "ads_email/website_deactivated.html",
            {
                "name": "Admin",  # website.user.first_name.capitalize() + "  " + website.user.last_name.capitalize(),
                "website": website,
                "url": config("WEBSITE_URL"),
            },
        )
        threading.Thread(
            target=sendmail,
            args=(
                [email,'info.algoridm@gmail.com'],
                message,
                message,
                subject,
            ),
        ).start()
        website.inactive_notified = True
        website.save()

        return True

    @staticmethod
    def send_website_reactivated_notification(website: Website):

        email = website.admin_email

        subject = "Website Reactivated"
        message = render_to_string(
            "ads_email/website_reactivated.html",
            {
                "name": "Admin",  # website.user.first_name.capitalize() + "  " + website.user.last_name.capitalize(),
                "website": website,
                "url": config("WEBSITE_URL"),
            },
        )
        threading.Thread(
            target=sendmail,
            args=(
                [email,'info.algoridm@gmail.com'],
                message,
                message,
                subject,
            ),
        ).start()
        website.inactive_notified = False
        website.inactive_notification_count=0
        website.save()

        return True

    @staticmethod
    def send_unpaid_hosting_invoice_notification(website: Website,invoice:HostingInvoice):

        email = website.admin_email
        print('sending')

        subject = "Unpaid Hosting Invoice"
        message = render_to_string(
            "ads_email/unpaid_hosting_invoice.html",
            {
                "name": website.admin_full_name,
                "amount": website.hosting_amount,
                "website": website,
                "payment":invoice.payment,
                "url": config("WEBSITE_URL"),
            },
        )
        threading.Thread(
            target=sendmail,
            args=(
                [email,'info.algoridm@gmail.com'],
                message,
                message,
                subject,
            ),
        ).start()
        invoice.unpaid_notification_sent = True
        invoice.save()
        return True

    @staticmethod
    def send_unpaid_email_invoice_notification(invoice:EmailInvoice):
        website = Website.objects.first()
        email = website.admin_email

        subject = "Unpaid Email Invoice"
        message = render_to_string(
            "ads_email/unpaid_email_invoice.html",
            {
                "name": website.admin_full_name,
                "amount": website.hosting_amount,
                "invoice": invoice,
                "payment":invoice.payment,
                "url": config("WEBSITE_URL"),
            },
        )
        threading.Thread(
            target=sendmail,
            args=(
                [email,'info.algoridm@gmail.com'],
                message,
                message,
                subject,
            ),
        ).start()
        invoice.unpaid_notification_sent = True
        invoice.unpaid_notification_count+=1
        invoice.save()
        return True


    @staticmethod
    def send_hosting_expiry_notification(website: Website):

        email = website.admin_email
        print('sending')
        subject = "Hosting Expiry Notification"
        message = render_to_string(
            "ads_email/hosting_expiry_notice.html",
            {
                "name":  website.admin_full_name,
                "amount": website.hosting_amount,
                "website": website,
                "url": config("WEBSITE_URL"),
            },
        )
        threading.Thread(
            target=sendmail,
            args=(
                [email,'info.algoridm@gmail.com'],
                message,
                message,
                subject,
            ),
        ).start()
        website.hosting_expiry_notified = True
        website.hosting_expiry_notification_date = datetime.now().date()
        website.save()
        return True



    @staticmethod
    def send_hosting_payment_receipt(website:Website,invoice:HostingInvoice):

        email = website.admin_email

        subject = f"Receipt for hosting payment"
        message = render_to_string(
            "ads_emails/hosting_payment_receipt.html",
            {
                "name":  website.admin_full_name,
                "website": website,
                "payment":invoice.payment,
                "url": config("WEBSITE_URL"),
            },
        )
        threading.Thread(
            target=sendmail,
            args=(
                [email],
                message,
                message,
                subject,
            ),
        ).start()

        return True

    

    # @staticmethod
    # def send_confirmation(user: User, email: str):
    #     NewEmail.objects.filter(user=user).delete()
    #     new_email = NewEmail.objects.create(user=user, email=email)
    #     access_instance = generate_access_token(custom=new_email.token)

    #     subject = "Verify your email"
    #     message = render_to_string(
    #         "activation_email.html",
    #         {
    #             "name": user.first_name.capitalize() + "  " + user.last_name.capitalize(),
    #             "otp": new_email.token,
    #         },
    #     )

    #     EmailThread(EmailSender([email], settings.EMAIL_CREDENTIALS['algoridm'], message, message, subject
    #                             )).start()

    #     return True

    # @staticmethod
    # def send_pending_user_confirmation(email: str, token: str):
    #     token = generate_access_token(custom=token)

    #     subject = "Verify your email"
    #     message = render_to_string(
    #         "activation_email.html",
    #         {
    #             "name": 'there',
    #             "otp": token,
    #         },
    #     )

    #     EmailThread(EmailSender([email], settings.EMAIL_CREDENTIALS['algoridm'], message, message, subject
    #                             )).start()

    #     return token

    # @staticmethod
    # def send_recovery(user: User):
    #     AccountToken.objects.filter(user=user).delete()
    #     token = AccountToken.objects.create(user=user, purpose="forgot_password")
    #     email = user.email
    #     subject = "Password reset"
    #     message = render_to_string(
    #         "forgot_password.html",
    #         {
    #             "name": user.first_name.capitalize() + "  " + user.last_name.capitalize(),
    #             "otp": token.token,
    #         },
    #     )

    #     EmailThread(EmailSender([email], settings.EMAIL_CREDENTIALS['algoridm'], message, message, subject
    #                             )).start()

    #     return True

    # @staticmethod
    # def send_token(user: User,purpose:str):
    #     AccountToken.objects.filter(user=user).delete()
    #     token = AccountToken.objects.create(user=user, purpose=purpose)
    #     email = user.email
    #     subject =  ' '.join(purpose.split('_')).capitalize()
    #     try:
    #         message = render_to_string(
    #             f"{purpose}.html",
    #             {
    #                 "name": user.first_name.capitalize() + "  " + user.last_name.capitalize(),
    #                 "otp": token.token,
    #             },
    #         )
    #     except:
    #         message = render_to_string(
    #             "general_token.html",
    #             {
    #                 "name": user.first_name.capitalize() + "  " + user.last_name.capitalize(),
    #                 "otp": token.token,
    #             },
    #         )

    #     EmailThread(EmailSender([email], settings.EMAIL_CREDENTIALS['algoridm'], message, message, subject
    #                             )).start()

    #     return True

    # @staticmethod
    # def send_otp(user: User,purpose:str):
    #     Otp.objects.filter(user=user).delete()
    #     token = generate_token()
    #     otp = Otp.objects.create(user=user, purpose=purpose,token= make_password(password=token) )
    #     email = user.email
    #     subject =  ' '.join(purpose.split('_')).capitalize()
    #     message = render_to_string(
    #         f"{purpose}.html",
    #         {
    #             "name": user.first_name.capitalize() + "  " + user.last_name.capitalize(),
    #             "otp": token,
    #         },
    #     )

    #     EmailThread(EmailSender([email], settings.EMAIL_CREDENTIALS['algoridm'], message, message, subject
    #                             )).start()

    #     return True

    # @staticmethod
    # def password_changed(user: User):
    #     subject = "Password Changed"
    #     email = user.email

    #     message = render_to_string(
    #         "password_changed.html",
    #         {
    #             "name": user.first_name.capitalize() + "  " + user.last_name.capitalize(),
    #         },
    #     )
    #     email_message = EmailMessage(
    #         subject=subject, body=message, to=[user.email])
    #     email_message.content_subtype = "html"
    #     EmailThread(EmailSender([email], settings.EMAIL_CREDENTIALS['algoridm'], message, message, subject
    #                             )).start()

    # @staticmethod
    # def send_access(user: User):
    #     subject = "Access Pin"
    #     access = AccessPin.objects.create(user=user)
    #     email = user.email

    #     access_instance = generate_access_token(
    #         public_key_key=APP_PUBLIC, custom=access.pin)

    #     message = render_to_string(
    #         "access_pin_email.html",
    #         {
    #             "name": user.first_name.capitalize() + "  " + user.last_name.capitalize(),
    #             "otp": access.pin
    #         },
    #     )
    #     email_message = EmailMessage(
    #         subject=subject, body=message, to=[user.email])
    #     email_message.content_subtype = "html"
    #     EmailThread(EmailSender([email], settings.EMAIL_CREDENTIALS['algoridm'], message, message, subject
    #                             )).start()

    #     return access_instance["encrypted_access"]

    # # @staticmethod
    # # def change_password_token(user:User):
    # #     token = AccountToken.objects.create(user=user, purpose = "password")
    # #     access_instance = generate_access_token(public_key_key=client_id, custom = token.token)

    # #     subject = "Change Password"
    # #     message = render_to_string(
    # #         "password_otp.html",
    # #         {
    # #             "name": user.first_name.capitalize() + "  " + user.last_name.capitalize(),
    # #             "otp": token.token,
    # #         },
    # #     )
    # #     email_message = EmailMessage(subject=subject, body=message, to=[user.email])
    # #     email_message.content_subtype = "html"
    # #     EmailThread(email_message).start()

    # #     return access_instance["encrypted_access"]
