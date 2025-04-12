import threading
from django.shortcuts import render, redirect
from django.core.exceptions import ObjectDoesNotExist
from django.contrib.auth.models import User
from django.template.loader import render_to_string
from django.views.generic.edit import FormView
from django.contrib import messages
from rest_framework.response import Response
from rest_framework.views import APIView
from django.views.generic.base import TemplateView
from django.contrib.auth.mixins import LoginRequiredMixin
from apps.academy.models import Profile
from apps.email.email_sender import sendmail
from .models import *
from django.contrib.auth.hashers import make_password, check_password
from django.contrib.auth import login, logout
from django.utils.crypto import get_random_string


class CustomLoginRequiredMixin(LoginRequiredMixin):
    redirect_field_name = 'go_to'


def get_profile(user):
    try:
        return Profile.objects.get(user=user)
    except ObjectDoesNotExist:
        return False



def get_redirect_url(request):
    return request.META['QUERY_STRING']

def contextObj(request):
    resources = list(Resources.objects.all())
    try:
        settings = Settings.objects.all()[0]
    except Exception:
        settings = ''

    data = {}
    try:
        logo = list(filter(lambda x: x.name == 'logo', resources))[0]
        data['logo'] = logo
    except Exception:
        pass
    try:
        favicon = Resources.objects.get(name='favicon')
        data['favicon'] = favicon
    except Exception:
        pass
    socials = SocialPlatforms.objects.all()
    data['socials'] = socials
    data['settings'] = settings
    return data


def sendaccountverificationcode(request,user:'User',redirecturl):
        unique_id = get_random_string(length=32)
        hand_shake = get_random_string(length=10)
        email_code = ConfirmationCodes.objects.create(purpose='activate account',
            code=make_password(unique_id), user=user, hand_shake=hand_shake)
        message = """Congratulations, your registration was successful. <br> Kindly click 
        on the link below to activate your account. <br> 
        You can copy the link to your browser it can't be opened here. <br>

        <b>Activation link </b> <br>

        <a href='https://{link}?{go_to}'>https://{link}?{go_to}</a>

        <br> <br>

        <b>Algoridm Team</b> """.format(go_to=redirecturl, link=request.META['HTTP_HOST']+redirect('confirm_email', email=user.email, code=unique_id, hand_shake=hand_shake).url)
        subject = "New account created"

        threading.Thread(
            target=sendmail,
            args=(
                [user.email],
                message,
                message,
                subject,
                'academy',
            ),
        ).start()


class ConfirmEmail(TemplateView):
    def get(self, request, email=None, code=None, hand_shake=None):
        html = 'accounts/email_confirmed.html'
        context = contextObj(request)
        try:
            redirecturl = get_redirect_url(request)
        except Exception:
            redirecturl = 'home'
        context['go_to'] = redirecturl
        try:
            confirmation_inst = ConfirmationCodes.objects.get(purpose='activate account',
                hand_shake=hand_shake, user__email=email)

            if check_password(code, confirmation_inst.code):
                user = confirmation_inst.user
                context['valid'] = True
                user.is_active = True
                user.save()
                confirmation_inst.delete()
                context['user'] = confirmation_inst.user
                try:
                    context['title'] = 'Email confirmed | ' + \
                        context['settings'].business_name
                except AttributeError:
                    pass
                # confirmation_inst.delete()
            else:
                context['invalid'] = True
                try:
                    context['title'] = 'Invalid link | ' + \
                        context['settings'].business_name
                except AttributeError:
                    pass
        except ObjectDoesNotExist:
            context['invalid'] = True
            try:
                context['title'] = 'Invalid link | ' + \
                    context['settings'].business_name
            except AttributeError:
                pass
        return render(request, html, context)


class Logout(TemplateView):
    def get(self, request):
        logout(request)
        try:
            redirecturl = get_redirect_url(request)
            return redirect(redirecturl)

        except Exception:
            return redirect('login')


class Signup(TemplateView):
    def get(self, request):
        html = 'accounts/signup.html'
        context = contextObj(request)
        try:
            redirecturl = get_redirect_url(request)
        except Exception:
            redirecturl = 'home'
        context['go_to'] = redirecturl
        context['title'] = "Signup | Algoridm"
        try:
            algoridm_logo = Resources.objects.get(name='algoridm_logo')
            context['algoridm_logo'] = algoridm_logo
        except Exception:
            pass

        try:
            context['title'] = 'Signup | Algoridm'
        except AttributeError:
            pass
        return render(request, html, context)

    def post(self, request):

        first_name = request.POST['first-name']
        last_name = request.POST['last-name']
        email = request.POST['email']
        phone_number = request.POST['phone-number']
        password = request.POST['password']
        gender = request.POST['gender']
        context = contextObj(request)

        html = 'accounts/email_sent.html'
        try:
            user = User.objects.get(email=email)
            messages.error(
                request, message="User with email  <b>{email}</b> already exist".format(email=email))
            return self.get(request)
        except ObjectDoesNotExist:
            pass
        
        try:
            context['title'] = 'Email sent | Algoridm Account'
        except AttributeError:
            pass
        user = User.objects.create(email=email, password=make_password(password),gender=gender,
                                   first_name=first_name, last_name=last_name,phone_number=phone_number)
        try:
            referral_code = request.GET.get('ref_code')
        except Exception:
            referral_code = None
        if referral_code:
            user.referred_by = referral_code
            user.save()
            try:
                partner = User.objects.get(user_id=referral_code)
                partner.referral_count+=1
                partner.save()
            except ObjectDoesNotExist:
                pass
        try:
            redirecturl = get_redirect_url(request)
        except Exception:
            redirecturl = 'dashboard'

        context['user'] = user
        sendaccountverificationcode(request,user,redirecturl)
        return render(request, html, context)





class ChangeAvatar(TemplateView):
    def get(self, request):
        html = 'accounts/edit_avatar.html'
        context = contextObj(request)
        try:
            redirecturl = get_redirect_url(request)
        except Exception:
            redirecturl = 'dashboard'
        context['go_to'] = redirecturl
        try:
            context['title'] = "Change profile picture | Algoridm Account"
        except AttributeError:
            pass
        return render(request, html, context)

    def post(self, request):

        avatar = request.FILES['avatar']
        # for filename, file in request.FILES.items():
        #     name = request.FILES[filename].name
        #     print(name)

        # context = contextObj(request)
        user = request.user
        user.avatar.save(avatar.name,avatar)

        return redirect('dashboard')



class Login(TemplateView):
    def get(self, request):
        html = 'accounts/login.html'
        context = contextObj(request)
        context['title'] = 'Login | Algoridm'
        try:
            redirecturl = get_redirect_url(request)
        except Exception:
            redirecturl = 'dashboard'
        context['go_to'] = redirecturl

        return render(request, html, context)

    def post(self, request):
        password = request.POST['password']
        email = request.POST['email']
        context = contextObj(request)
        try:
            redirecturl = request.META['query_string']
        except Exception:
            redirecturl = 'dashboard'
        context['go_to'] = redirecturl
        try:
            user = User.objects.get(email=email)
            try:
                user = User.objects.get(email=email)
                if check_password(password, user.password):
                    if user.is_active:
                        login(request, user)
                    else:
                        print(user.email)
                        sendaccountverificationcode(request, user,redirecturl)
                        messages.error(
                            request, message="Hi, your account has not being verified. A confirmation email has been sent to your email. Click on the link to activate your account")
                        return self.get(request)                    
                    redirecturl = request.GET.get('go_to')
                    if redirecturl:
                        pass
                    else:
                        redirecturl = 'dashboard'
                    return redirect(redirecturl)
                else:
                    messages.error(
                        request, message="Invalid login credentials")
                    return self.get(request)                       

            except ObjectDoesNotExist:
                messages.error(
                    request, message="Invalid login credentials")
                return self.get(request)
            
        except ObjectDoesNotExist:
            
            messages.error(
                request, message="Invalid login credentials")
            return self.get(request)




class Dashboard( TemplateView):

    def get(self, request):
        html = 'accounts/dashboard.html'
        context = contextObj(request)
        user=request.user

        try:
            context['title'] = 'Dashboard | Algoridm Account'
        except AttributeError:
            pass

        return render(request, html, context)


class ChooseProfile( TemplateView):

    def get(self, request):
        html = 'accounts/choose_profile.html'
        context = contextObj(request)
        user=request.user
        try:
            context['title'] = 'Choose profile | Algoridm Account'
        except AttributeError:
            pass

        return render(request, html, context)


class SetProfile( TemplateView):

    def get(self, request,profile):
        try:
            user_profile = Profile.objects.get_or_create(user=request.user)[0]
            user_profile.status = profile
            user_profile.save()   
        except Exception:
            messages.error(request,'An error occured. Please try again later')   
            return redirect('choose_profile')  
        if profile == 'student':
            return redirect('student_dashboard')
        elif profile == 'owner':
            return redirect('academy_dashboard')
        elif profile == 'teacher':
            return redirect('instructor_dashboard')


class ForgotPassword(TemplateView):
    def get(self, request):
        html = 'accounts/forgot_password.html'
        context = contextObj(request)
        context['title'] = 'Forgot password | Algoridm'
        try:
            redirecturl = get_redirect_url(request)
        except Exception:
            redirecturl = 'login'
        context['go_to'] = redirecturl

        return render(request, html, context)

    def post(self, request):
        email = request.POST['email']
        context = contextObj(request)
        try:
            redirecturl = request.META['query_string']
        except Exception:
            redirecturl = 'login'
        context['go_to'] = redirecturl
        try:
            user = User.objects.get(email=email)
        except ObjectDoesNotExist:

            messages.error(
                request, message=f"User with email {email} not found")
            return self.get(request)
        unique_id = get_random_string(length=32)
        hand_shake = get_random_string(length=10)
        unused_codes =  ConfirmationCodes.objects.filter(purpose='change password',is_used=False)
        for code in unused_codes:
            code.delete()
        password_code = ConfirmationCodes.objects.create(purpose='change password',
            code=make_password(unique_id), user=user, hand_shake=hand_shake)
        context['user'] = user
        context['link']=f"{request.META['HTTP_HOST']}{redirect('change_password').url}?email={email}&code={unique_id}&hand_shake={hand_shake}&go_to={redirecturl}"
        message = render_to_string('accounts/emails/change_password.html',context) 
        subject = "Forgot password"
        
        threading.Thread(
            target=sendmail,
            args=(
                [user.email],
                message,
                message,
                subject,
            ),
        ).start()
        messages.success(
                request, message="A password reset link has been sent to your email")
        return self.get(request)



class ChangePassword(APIView,TemplateView):
    def get(self, request,):
        html = 'accounts/change_password.html'
        context = contextObj(request)
        try:
            redirecturl = get_redirect_url(request)
        except Exception:
            redirecturl = 'login'
        context['go_to'] = redirecturl
        email = request.GET.get('email')
        hand_shake = request.GET.get('hand_shake')
        code = request.GET.get('code')

        try:
            confirmation_inst = ConfirmationCodes.objects.get(purpose='change password',
                hand_shake=hand_shake, user__email=email)

            if check_password(code, confirmation_inst.code):
                context['valid'] = True                
                context['email'] = email
                context['code'] = code

                context['hand_shake'] = hand_shake
                context['user'] = confirmation_inst.user
                try:
                    context['title'] = 'Change Password | Algoridm'
                except AttributeError:
                    pass
                # confirmation_inst.delete()
            else:
                context['invalid'] = True
                try:
                    context['title'] = 'Change password | Algoridm'
                except AttributeError:
                    pass
        except ObjectDoesNotExist:
            context['invalid'] = True
            try:
                context['title'] = 'Invalid link | Algoridm'
            except AttributeError:
                pass
        return render(request, html, context)




    def post(self, request,):
        html = 'accounts/password_changed.html'
        context = contextObj(request)
        try:
            redirecturl = get_redirect_url(request)
        except Exception:
            redirecturl = 'login'
        context['go_to'] = redirecturl
        email = request.POST['email']
        hand_shake = request.POST['hand_shake']
        code = request.POST['code']
        password = request.POST['password']
        context['title'] = 'Change Password | Algoridm'

        try:
            confirmation_inst = ConfirmationCodes.objects.get(purpose='change password',
                hand_shake=hand_shake, user__email=email)

            if check_password(code, confirmation_inst.code):
                context['valid'] = True
                user = User.objects.get(email=email)
                user.set_password(password)
                user.save()

            else:
                context['invalid'] = True

        except ObjectDoesNotExist:
            context['invalid'] = True
        html = render_to_string(html,context)

        return Response({'html':html})
