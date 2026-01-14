from django.core.exceptions import ObjectDoesNotExist
from django.contrib.auth.models import User
from rest_framework.response import Response
from rest_framework.views import APIView,status
from datetime import timedelta
from django.utils import timezone
from django.contrib.auth.mixins import LoginRequiredMixin
from apps.account.serializers import PlanSerializer, ProfessionalProfileSerializer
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



    def post(self, request):
        try:
            # Deactivate previous active plans
            previous_plans = Plan.objects.filter(user=request.user, is_active=True)
            for plan in previous_plans:
                plan.is_active = False
                plan.save()

            # Create the new plan
            new_plan = Plan.objects.create(user=request.user, name=request.data['name'])
            plan_data = PlanSerializer(new_plan, many=False).data

            # === Set free trial if this is the user's first subscription ===
            if not request.user.free_trial_end_date:
                # Let's assume 30 days free trial
                request.user.free_trial_end_date = timezone.now().date() + timedelta(days=30)
                request.user.save()

            return Response({'plan': plan_data, 'status': 'success'}, status=status.HTTP_200_OK)

        except ObjectDoesNotExist:
            return Response({'status': 'error', 'error': 'Plan not found'}, status=status.HTTP_200_OK)



class InovicesView(APIView):
    permission_classes = ([IsAuthenticated])

    def get(self,request):

        invoices = Invoice.objects.filter(user=request.user).order_by('-date_time_added')
        invoices = InvoiceSerializer(invoices,many=True).data
        return Response({'invoices':invoices,'status':'success'},status=status.HTTP_200_OK)



class ProfessionalProfileView(APIView):
    permission_classes=([IsAuthenticated])
    def get(self, request):
        username=request.GET.get('username').lower()
        try:
            profile = ProfessionalProfileSerializer(ProfessionalProfile.objects.get(username=username),many=False).data
            return Response({'status':'success','profile':profile},status=status.HTTP_200_OK)
        except ObjectDoesNotExist:
            return Response({'status':'error','error':'Profile not found'},status=status.HTTP_404_NOT_FOUND)
        


class UserProfessionalProfileView(APIView):
    permission_classes=([IsAuthenticated])
    def get(self, request):
        try:
            profile = ProfessionalProfileSerializer(ProfessionalProfile.objects.get_or_create(user=request.user)[0],many=False).data
            return Response({'status':'success','profile':profile},status=status.HTTP_200_OK)
        except ObjectDoesNotExist:
            return Response({'status':'error','error':'Profile not found',},status=status.HTTP_404_NOT_FOUND)
        
    def put(self, request):
        profile = ProfessionalProfile.objects.get(user=request.user)
        profile = ProfessionalProfileSerializer(instance = profile, data=request.data, partial=True)
        if profile.is_valid():
            profile = profile.save()
            profile = ProfessionalProfileSerializer(ProfessionalProfile.objects.get_or_create(user=request.user)[0],many=False).data
            return Response({'status':'success','profile':profile},status=status.HTTP_200_OK)
        return Response({'status':'error','error':'Invalid data',},status=status.HTTP_400_BAD_REQUEST)


class CheckUsername(APIView):

    queryset = User.objects.all()
    serializer_class = ProfessionalProfileSerializer


    def post(self,request):
        username =str(request.data['username']).lower()
        try:
            user= ProfessionalProfile.objects.get(username=username)
            return Response({'status':'success','exist':True},status=status.HTTP_202_ACCEPTED)
        except ObjectDoesNotExist:
            return Response({'status':'success','exist':False},status=status.HTTP_202_ACCEPTED)