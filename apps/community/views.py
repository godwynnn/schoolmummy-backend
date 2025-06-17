import threading
from rest_framework.views import APIView,status
from rest_framework.response import Response
from django.shortcuts import render, redirect
from django.core.exceptions import ObjectDoesNotExist
from rest_framework.permissions import IsAuthenticated,AllowAny

from apps.community.serializer import StatusSerializer
from .models import *
from apps.job.serializer import JobApplicationSerializer, JobSerializer, TeacherSerializer
from django.conf import settings
from django.template.loader import render_to_string


class AllStatuses(APIView):
    parser_classes = ()
    authentication_classes = ()
    def get(self, request):
        statuses = StatusSerializer(Status.objects.all().order_by('-pk'),many=True).data
        return Response({'status':'success','statuses':statuses},status=status.HTTP_200_OK)
    
class UserAllStatuses(APIView):

    def get(self, request):
        statuses = StatusSerializer(Status.objects.all().order_by('-pk'),many=True).data
        return Response({'status':'success','statuses':statuses},status=status.HTTP_200_OK)
    

    
class Statuses(APIView):

    def get(self, request):
        statuses = StatusSerializer(Status.objects.all().order_by('-pk'),many=True).data
        return Response({'status':'success','statuses':statuses},status=status.HTTP_200_OK)
    
    def post(self,request):
        request.data['user']= request.user.pk
        serialized_status = StatusSerializer(data=request.data)
        if serialized_status.is_valid():
            status_instance = serialized_status.save()
            try:
                space_id = request.data['space_id']
                space = Space.objects.get(id=space_id)
                space.statuses.add(status_instance)
            except KeyError:
                pass
            statuses = StatusSerializer(Status.objects.all().order_by('-pk'),many=True).data
            return Response({'status':'success','statuses':statuses},status=status.HTTP_200_OK)
        else:
            return Response({'status':'error','error':str(serialized_status.errors)},status=status.HTTP_200_OK)