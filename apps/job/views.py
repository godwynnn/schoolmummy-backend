from rest_framework.views import APIView,status
from rest_framework.response import Response
from django.shortcuts import render, redirect
from django.core.exceptions import ObjectDoesNotExist

from apps.instructor.models import Teacher
from apps.job.serializer import TeacherSerializer


def get_all_teachers():
    teachers =TeacherSerializer(Teacher.objects.filter(is_deleted=False), many=True).data
    return teachers


class Teachers(APIView):
    def get(self, request):
        return Response({'status':'success','teachers':get_all_teachers()},status=status.HTTP_200_OK)
    

class TeacherView(APIView):
    def get(self, request):
        username=request.GET.get('username')
        teacher = TeacherSerializer(Teacher.objects.get(user__username=username),many=False).data
        return Response({'status':'success','teacher':teacher},status=status.HTTP_200_OK)
    