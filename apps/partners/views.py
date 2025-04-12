import math
from django.core.paginator import Paginator, PageNotAnInteger, EmptyPage
from django.shortcuts import render, redirect
from django.core.exceptions import ObjectDoesNotExist
from django.db import utils
from django.contrib import auth
from django.contrib.auth.models import User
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
from django.contrib.auth.hashers import make_password, check_password
from django.contrib.auth import login, logout
from django.utils.crypto import get_random_string
from sms import settings
from apps.student.models import Applications


class CustomLoginRequiredMixin(LoginRequiredMixin):
    redirect_field_name = 'go_to'


def get_redirect_url(request):
    return request.META['QUERY_STRING']

def contextObj(request):
    data = {}
    data['platform'] = 'partners'
    return data


class Partner(TemplateView):
    def get(self, request):
        html = 'partners/partners.html'
        context = contextObj(request)

        try:
            context['title'] = 'Partner program | Algoridm Partners' 
        except AttributeError:
            pass
        return render(request, html, context)


class PartnerDashboard( TemplateView):

    def get(self, request):
        html = 'partners/dashboard.html'
        context = contextObj(request)
        user=request.user

        try:
            context['title'] = 'Partner | Algoridm Platforms'
        except AttributeError:
            pass
        try:
            referrals = Applications.objects.filter(referred_by=user)
            context['referrals'] = referrals
        except ObjectDoesNotExist:
            pass

        return render(request, html, context)


class PartnerStudents( TemplateView):

    def get(self, request):
        html = 'partners/students.html'
        context = contextObj(request)
        user=request.user

        try:
            context['title'] = 'Students | Algoridm'
        except AttributeError:
            pass

        applications = Applications.objects.filter(
            referred_by=user)
        context['referrals'] = applications

        return render(request, html, context)


