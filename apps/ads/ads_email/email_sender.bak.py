import smtplib  
import email.utils
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
import ssl
from bluemaxacademy import settings
from django.contrib.auth.models import User


def sendmail(RECIPIENT,BODY_TEXT,BODY_HTML,SUBJECT,CREDENTIALS, customize = None,**kwargs):
    CREDENTIALS = settings.EMAIL_CREDENTIALS
    SMTP_PASSWORDS = settings.SMTP_PASSWORDS
    SMTP_USERS = settings.SMTP_USERS
    SENDER = CREDENTIALS['EMAIL_HOST_USER']
    SENDERNAME = CREDENTIALS['SENDER']
    RECIPIENT  = ', '.join(RECIPIENT)
    USERNAME_SMTP = CREDENTIALS['EMAIL_HOST_USER']
    PASSWORD_SMTP = CREDENTIALS['EMAIL_HOST_PASSWORD']
    HOST = CREDENTIALS['EMAIL_HOST']
    PORT = CREDENTIALS['EMAIL_PORT']
    msg = MIMEMultipart('alternative')
    msg['Subject'] = SUBJECT
    msg['From'] = email.utils.formataddr((SENDERNAME, SENDER))
    msg['To'] = RECIPIENT
    part1 = MIMEText(BODY_TEXT, 'plain')
    part2 = MIMEText(BODY_HTML, 'html')
    msg.attach(part1)
    msg.attach(part2)

    # try:
    #     fp = open(settings.logo.path, 'rb')
    #     msgImage = MIMEImage(fp.read())
    #     fp.close()
    #     msgImage.add_header('Content-ID', '<logo>')
    #     msg.attach(msgImage)
    # except Exception:
    #     pass

    if customize:
        customize(msg,emailid=kwargs['emailid'])
        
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
    context = ssl.create_default_context()
    for user in range(len(SMTP_USERS)):    
        with smtplib.SMTP(HOST, PORT) as server:
            try:
                server.ehlo()  # Can be omitted
                server.starttls(context=context)
                server.ehlo()  # Can be omitted
                try:
                    server.login(SMTP_USERS[user], SMTP_PASSWORDS[user])
                    server.sendmail(SMTP_USERS[user], RECIPIENT.split(','), msg.as_string())
                    server.close()
                    # print('Email sent')
                    break
                except Exception as e:

                    
                    print("Email not sent")
                    print(SMTP_USERS[user])                    
                    print(e)
                    continue
                    # print(f'error {SMTP_USERS[user]}')
                    # raise ValueError(e)
            except Exception as e:
                print(e)
            else:
                return True
    # with smtplib.SMTP(HOST, PORT) as server:
    #     try:
    #         server.ehlo()  # Can be omitted
    #         server.starttls(context=context)
    #         server.ehlo()  # Can be omitted
    #         server.login(USERNAME_SMTP, PASSWORD_SMTP)
    #         server.sendmail(USERNAME_SMTP, RECIPIENT.split(','), msg.as_string())
    #         server.close()
    #     except Exception as e:
    #         raise ValueError(e)
    #     else:
    #         return True

    # try:  
    #     server = smtplib.SMTP(HOST, PORT)
    #     server.starttls()
    #     server.login(USERNAME_SMTP, PASSWORD_SMTP)
    #     server.sendmail(USERNAME_SMTP, RECIPIENT.split(','), msg.as_string())
    #     server.close()
    # except Exception as e:
    #     raise ValueError(e)
    # else:
    #     return True



def login_server(SMTP_USER,SMTP_PASSWORD,CREDENTIALS):
    HOST = CREDENTIALS['EMAIL_HOST']
    PORT = CREDENTIALS['EMAIL_PORT']
    context = ssl.create_default_context()
  
    with smtplib.SMTP(HOST, PORT) as server:
        server.ehlo()  # Can be omitted
        server.starttls(context=context)
        server.ehlo()  # Can be omitted
        server.login(SMTP_USER, SMTP_PASSWORD)
        return server

def prepare_message(RECIPIENT,BODY_TEXT,BODY_HTML,SUBJECT,CREDENTIALS, customize = None,**kwargs):
    SENDER = CREDENTIALS['EMAIL_HOST_USER']
    SENDERNAME = CREDENTIALS['SENDER']
    RECIPIENT  = ', '.join(RECIPIENT)
    USERNAME_SMTP = CREDENTIALS['EMAIL_HOST_USER']
    PASSWORD_SMTP = CREDENTIALS['EMAIL_HOST_PASSWORD']
    HOST = CREDENTIALS['EMAIL_HOST']
    PORT = CREDENTIALS['EMAIL_PORT']
    msg = MIMEMultipart('alternative')
    msg['Subject'] = SUBJECT
    msg['From'] = email.utils.formataddr((SENDERNAME, SENDER))
    msg['To'] = RECIPIENT
    part1 = MIMEText(BODY_TEXT, 'plain')
    part2 = MIMEText(BODY_HTML, 'html')
    msg.attach(part1)
    msg.attach(part2)

    # try:
    #     fp = open(settings.logo.path, 'rb')
    #     msgImage = MIMEImage(fp.read())
    #     fp.close()
    #     msgImage.add_header('Content-ID', '<logo>')
    #     msg.attach(msgImage)
    # except Exception:
    #     pass

    if customize:
        customize(msg,emailid=kwargs['emailid'])
    return msg


def send_personalized_broadcast_mail(server:'smtplib.SMTP',msg,scheduled_email, receiver:User,SMTP_USER):
    RECIPIENT  = ', '.join([receiver.email])

    try:
        server.sendmail(SMTP_USER, RECIPIENT.split(','),msg.as_string())
        # print('Email sent to', RECIPIENT.split(','))
        scheduled_email.successful_array = scheduled_email.successful_array+ f'{receiver.pk},'
        # scheduled_email.batch_sent +=1
        scheduled_email.save() 
        return True
    except Exception as e:
        print("Email not sent")
        print(SMTP_USER)
        # print(e)
        return False
        # print(f'error {SMTP_USERS[user]}')
        # raise ValueError(e)
    

