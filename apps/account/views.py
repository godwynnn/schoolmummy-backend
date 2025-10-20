from django.core.exceptions import ObjectDoesNotExist
from django.contrib.auth.models import User
from rest_framework.response import Response
from rest_framework.views import APIView,status
from django.contrib.auth.mixins import LoginRequiredMixin
from apps.account.serializers import PlanSerializer
from apps.pay.models import Invoice
from apps.pay.serializers import InvoiceSerializer
from .models import *
from rest_framework.permissions import IsAuthenticated


class CustomLoginRequiredMixin(LoginRequiredMixin):
    redirect_field_name = 'go_to'


def get_redirect_url(request):
    return request.META['QUERY_STRING']


class PlanView(APIView):

    queryset = User.objects.all()
    permission_classes = ([IsAuthenticated])

    def get(self,request):

        plans = Plan.objects.filter(user=request.user).order_by('date_time_added')
        plan=False
        if plans:
            plan = plans.last()
            plan = PlanSerializer(plan,many=False).data
        return Response({'plan':plan,'status':'success'},status=status.HTTP_200_OK)

    def post(self,request):
        try:
         
            previous_plans = Plan.objects.filter(user=request.user,is_active = True)
            for plan in previous_plans.all():
                plan.is_active = False
                plan.save()
            new_plan = Plan.objects.create(user = request.user, name = request.data['name'])
            plan = PlanSerializer(new_plan,many=False).data
            return Response({'plan':plan,'status':'success'},status=status.HTTP_200_OK)
        except ObjectDoesNotExist:
            return Response({'status':'error','error':'Plan not found'},status=status.HTTP_200_OK)
  


class InovicesView(APIView):
    permission_classes = ([IsAuthenticated])

    def get(self,request):

        invoices = Invoice.objects.filter(user=request.user).order_by('-date_time_added')
        invoices = InvoiceSerializer(invoices,many=True).data
        return Response({'invoices':invoices,'status':'success'},status=status.HTTP_200_OK)

