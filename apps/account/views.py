import threading
from django.shortcuts import render, redirect
from django.core.exceptions import ObjectDoesNotExist
from django.contrib.auth.models import User
from django.template.loader import render_to_string
from django.views.generic.edit import FormView
from django.contrib import messages
from rest_framework.response import Response
from rest_framework.views import APIView,status
from django.views.generic.base import TemplateView
from django.contrib.auth.mixins import LoginRequiredMixin
from apps.account.serializers import PlanSerializer
from apps.pay.models import MonthlySubscription
from apps.pay.serializers import MonthlySubscriptionSerializer
from .models import *
from rest_framework.permissions import IsAuthenticated,AllowAny
from django.utils.crypto import get_random_string


class CustomLoginRequiredMixin(LoginRequiredMixin):
    redirect_field_name = 'go_to'


def get_redirect_url(request):
    return request.META['QUERY_STRING']


class PlanView(APIView):

    queryset = User.objects.all()
    permission_classes = ([IsAuthenticated])

    def get(self,request):

        plans = Plan.objects.filter(user=request.user).order_by('date_time_added')
        plan=''
        if plans:
            plan = plans.last()
            plan = PlanSerializer(plan,many=False).data
        return Response({'plan':plan,'status':'success'},status=status.HTTP_200_OK)

    def post(self,request):
        try:
            try:
                previous_similar_plan = Plan.objects.get(user=request.user,is_active = True)
                previous_similar_plan.is_active = False
                previous_similar_plan.save()
            except ObjectDoesNotExist:
                pass
            chosen_plan = Plan.objects.create(user=request.user, name=request.data['name'])
            serialized_plan = PlanSerializer(chosen_plan,many=False).data
            return Response({'plan':serialized_plan,'status':'success'},status=status.HTTP_200_OK)
        except ObjectDoesNotExist:
            return Response({'status':'error','error':'Plan not found'},status=status.HTTP_200_OK)
  


class InovicesView(APIView):
    permission_classes = ([IsAuthenticated])

    def get(self,request):

        invoices = MonthlySubscription.objects.filter(user=request.user).order_by('-date_time_added')
        invoices = MonthlySubscriptionSerializer(invoices,many=True).data
        return Response({'invoices':invoices,'status':'success'},status=status.HTTP_200_OK)

