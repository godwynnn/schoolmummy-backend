from apps.ads.ads_email.email_sender import sendmail
import threading
from typing import Any
from django.core.paginator import Paginator, PageNotAnInteger, EmptyPage
from django.shortcuts import render, redirect
from django.core.exceptions import ObjectDoesNotExist
from django.db import utils
from django.contrib import auth
from django.contrib.auth.models import User
from django.template.loader import render_to_string
from django.shortcuts import get_object_or_404
from django.urls import reverse
from django.views.generic.edit import FormView
from django.contrib import messages
from django.http import HttpResponse, JsonResponse
from rest_framework.response import Response
from django.views import View
from rest_framework.views import APIView, status
from django.views.generic.base import TemplateView
from django.http import HttpResponseRedirect
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from .models import *
from django.contrib.auth.hashers import make_password, check_password
from django.contrib.auth import login, logout
from django.utils.crypto import get_random_string


class CustomLoginRequiredMixin(LoginRequiredMixin):
    redirect_field_name = 'go_to'


class ProfileCheck():
    
    def dispatch(self,request, *args, **kwargs):
        try:
            profile = AdsProfile.objects.get(user=request.user)
        except ObjectDoesNotExist:
            return redirect(f"{reverse('update_profile')}?go_to={request.path}")        
        return super().dispatch(request, *args, **kwargs)





def get_redirect_url(request):
    return request.GET.get('go_to')

def contextObj(request):

    data = {}
    return data


def sendaccountverificationcode(request,user,redirecturl):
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
            ),
        ).start()


class ConfirmEmail(TemplateView):
    def get(self, request, email=None, code=None, hand_shake=None):
        html = 'ads_auth/email_confirmed.html'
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




class Signup(TemplateView):
    def get(self, request):
        html = 'ads_auth/signup.html'
        context = contextObj(request)
        try:
            redirecturl = get_redirect_url(request)
        except Exception:
            redirecturl = 'home'
        context['go_to'] = redirecturl
        context['title'] = "Signup | Algoridm"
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

        html = 'ads_auth/email_sent.html'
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
        user = User.objects.create(email=email, password=make_password(password),
                                   first_name=first_name, last_name=last_name,is_superuser=True)
        profile = AdsProfile.objects.get_or_create(user)[0]
        profile.gender = gender
        profile.phone_number = phone_number

        try:
            redirecturl = get_redirect_url(request)
        except Exception:
            redirecturl = 'dashboard'

        context['user'] = user
        sendaccountverificationcode(request,user,redirecturl)
        return render(request, html, context)





class UpdateProfile( TemplateView):
    def get(self, request):
        html = 'ads_auth/update_profile.html'
        context = contextObj(request)
        try:
            redirecturl = get_redirect_url(request)
        except Exception:
            redirecturl = 'ads_dashbaord'
        context['go_to'] = redirecturl
        context['title'] = "Update profile | Algoridm"
        return render(request, html, context)

    def post(self, request):

        first_name = request.POST['first-name']
        last_name = request.POST['last-name']
        phone_number = request.POST['phone-number']
        gender = request.POST['gender']
        context = contextObj(request)
        user = User.objects.filter(email=request.user.email).update(first_name=first_name, last_name=last_name,)
        user = User.objects.get(email=request.user.email)
        try:
            profile = AdsProfile.objects.get(user=user)
        except ObjectDoesNotExist:
            profile = AdsProfile.objects.create(user=user)
        profile.phone_number = str(phone_number)
        profile.gender =str(gender)
        profile.save()
        try:
            redirect_url = get_redirect_url(request)
        except Exception:
            redirect_url = 'ads_dashboard'

        context['user'] = user
        messages.success(request, message='Profile updated successfully')
        return redirect(redirect_url)



class ChangeAvatar(TemplateView):
    def get(self, request):
        html = 'ads_auth/edit_avatar.html'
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



class Logout(View):
    def get(self, request):
        if request.user.is_authenticated:
            logout(request)
        return redirect('ads_dashboard')


class Login(View):
    def get(self, request):
        user=request.user
        if user.is_authenticated and user.is_superuser :
            return redirect('ads_dashboard')
        html = 'ads_auth/login.html'
        context = contextObj(request)
        context['title'] = 'Login | Algoridm'
        try:
            redirecturl = 'ads_dashboard'
        except Exception:
            redirecturl = 'ads_dashboard'
        context['go_to'] = redirecturl

        return render(request, html, context)

    def post(self, request):
        password = request.POST['password']
        email = request.POST['email']
        context = contextObj(request)
        try:
            redirecturl = request.META['query_string']
        except Exception:
            redirecturl = 'ads_dashboard'
        context['go_to'] = redirecturl
        try:
            user = User.objects.get(email=email)
        except ObjectDoesNotExist:
            try:
                user = User.objects.get(username=email)
            except ObjectDoesNotExist:
                messages.error(
                    request, message="Invalid login credentials")
                return self.get(request)
        if user.is_superuser:
            if check_password(password, user.password):
                if user.is_active:
                    login(request, user)
                else:
                    sendaccountverificationcode(request, user,redirecturl)
                    messages.error(
                        request, message="Hi, your account has not being verified. A confirmation email has been sent to your email. Click on the link to activate your account")
                    return self.get(request)                    
                redirecturl = request.GET.get('go_to')
                if redirecturl:
                    pass
                else:
                    redirecturl = 'ads_dashboard'
                return redirect(redirecturl)
            
            else:
                messages.error(
                    request, message="Invalid login credentials")
                return self.get(request)   
        else:
            messages.error(
                request, message="Please login with admin credentials")
            return self.get(request)  


class Dashboard( TemplateView):

    def get(self, request):
        html = 'ads_auth/dashboard.html'
        context = contextObj(request)
        user=request.user

        try:
            context['title'] = 'Dashboard | Algoridm Account'
        except AttributeError:
            pass

        return render(request, html, context)




class ForgotPassword(TemplateView):
    def get(self, request):
        html = 'ads_auth/forgot_password.html'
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
        message = render_to_string('ads_auth/emails/change_password.html',context) 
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
        html = 'ads_auth/change_password.html'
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
        html = 'ads_auth/password_changed.html'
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
