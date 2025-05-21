from datetime import datetime
from email.mime.image import MIMEImage
import smtplib  
import email.utils
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from apps.student import models
from django.conf import settings


class EmailSender():
    def __init__(self,RECIPIENT,CREDENTIALS,BODY_TEXT,BODY_HTML,SUBJECT, customize = None,**kwargs) -> None:
        self.SENDER = CREDENTIALS['EMAIL_HOST_USER']
        self.SENDERNAME = CREDENTIALS['SENDER']
        self.RECIPIENT  = ', '.join(RECIPIENT)
        self.USERNAME_SMTP = CREDENTIALS['EMAIL_HOST_USER']
        self.PASSWORD_SMTP = CREDENTIALS['EMAIL_HOST_PASSWORD']
        self.HOST = CREDENTIALS['EMAIL_HOST']
        self.PORT = CREDENTIALS['EMAIL_PORT']
        self.msg = MIMEMultipart('alternative')
        self.BODY_TEXT = BODY_TEXT
        self.BODY_HTML = BODY_HTML
        self.SUBJECT = SUBJECT
        self.customize=customize

    def sendmail(self,):

        
        self.msg['Subject'] = self.SUBJECT
        self.msg['From'] = email.utils.formataddr((self.SENDERNAME, self.SENDER))
        self.msg['To'] = self.RECIPIENT
        self.part1 = MIMEText(self.BODY_TEXT, 'plain')
        self.part2 = MIMEText(self.BODY_HTML, 'html')
        self.msg.attach(self.part1)
        self.msg.attach(self.part2)

        # try:
        #     fp = open(settings.logo.path, 'rb')
        #     msgImage = MIMEImage(fp.read())
        #     fp.close()
        #     msgImage.add_header('Content-ID', '<logo>')
        #     msg.attach(msgImage)
        # except Exception:
        #     pass

        if self.customize:
            self.customize(self.msg,emailid=self.kwargs['emailid'])
            
        # socials = gmodels.SocialLink.objects.all()
        # for social in socials:
        #     try:
        #         fp = open(social.image.path, 'rb')
        #         msgImage = MIMEImage(fp.read())
        #         fp.close()
        #         msgImage.add_header('Content-ID', '<'+social.name+'>')
        #         msg.attach(msgImage)
        #     except Exception:
        #         pass
    def send(self):
        self.sendmail()
        try:  
            server = smtplib.SMTP_SSL(self.HOST, 465)
            server.login(self.USERNAME_SMTP, self.PASSWORD_SMTP)
            server.sendmail(self.USERNAME_SMTP, self.RECIPIENT.split(','), self.msg.as_string())
            server.close()
        except Exception as e:
            print ("Error: ", e)
        else:
            
            print ("Email sent!")
            return True

