
import threading
from django.shortcuts import render, redirect
from django.core.exceptions import ObjectDoesNotExist
from django.db import utils
from django.contrib import auth
from django.urls import reverse
from apps.ads.ads_aps import scheduled_tasks
from apps.ads.ads_auth.models import User
from django.template.loader import render_to_string
from django.shortcuts import get_object_or_404
from django.views.generic.edit import FormView
from django.contrib import messages
from django.http import HttpResponse, JsonResponse
from django.views import View
from django.views.generic.base import TemplateView
from django.http import HttpResponseRedirect
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from apps.ads.ads_auth.views import  ProfileCheck
from apps.ads.ads_core.serializers import WebsiteSerializer
from apps.ads.ads_core.threads import EmailThread
from django.contrib.auth.hashers import make_password, check_password
from django.contrib.auth import login, logout
from django.utils.crypto import get_random_string
from apps.ads.ads_email.serializers import EmailSerializer
from apps.ads.ads_pay.views import import_string
from .models import (ScheduledEmail, Email)
from django.db.models import Q
from rest_framework.views import APIView, status
from rest_framework.response import Response


def get_redirect_url(request):
    return request.META['QUERY_STRING']


def contextObj(request):
    data = {}
    data['platform'] = 'ads'
    return data


class Dashboard(ProfileCheck, TemplateView):

    def get(self, request):

        context = contextObj(request)
        html = 'ads_email/details.html'           
        emails =Email.objects.all()
        scheduledemails = list(ScheduledEmail.objects.all())
        completed_scheduled_emails = list(filter(lambda x:x.is_completed==True,scheduledemails))
        scheduled_emails_in_progress = list(filter(lambda x:x.is_completed==False,scheduledemails))
        context['emails'] = emails
        context['completed_scheduled_emails'] = completed_scheduled_emails
        context['scheduled_emails_in_progress'] = scheduled_emails_in_progress

        email_addresses_count = User.objects.filter(is_superuser=False,is_active=True).count()
        context['email_addresses_count'] = email_addresses_count

        context['title'] = f'Email | Algoridm Digital Services'

        return render(request, html, context)
    

class CreateEmail(ProfileCheck, TemplateView):

    def get(self, request):
        html = 'ads_email/create_email.html'
        context = contextObj(request)
        email_addresses_count = User.objects.filter(is_superuser=False,is_active=True).count()
        context['email_addresses_count'] = email_addresses_count
        try:
            context['title'] = 'Create Email | Algoridm Digital Services'
        except AttributeError:
            pass

        return render(request, html, context)


    def post(self,request):

        email = EmailSerializer(data = request.POST)
        if not email.is_valid(raise_exception=True): 
            messages.error(request, message='Error! Invalid details')
            return self.get(request)
        email = email.save()
        threading.Thread(target=scheduled_tasks.CreateEmailInvoice).start()
        messages.success(request, message='Email was created successfully.')
        return redirect('ads_dashboard')
