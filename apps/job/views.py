from rest_framework.views import APIView,status
from rest_framework.response import Response
from django.shortcuts import render, redirect
from django.core.exceptions import ObjectDoesNotExist

from apps.instructor.models import Teacher
from apps.job.models import Job
from apps.job.serializer import JobSerializer, TeacherSerializer


def get_all_teachers():
    teachers =TeacherSerializer(Teacher.objects.filter(is_deleted=False), many=True).data
    return teachers

def get_all_jobs(request):
    jobs =JobSerializer(Job.objects.filter(user=request.user,is_deleted=False), many=True).data
    return jobs


class Teachers(APIView):
    def get(self, request):
        return Response({'status':'success','teachers':get_all_teachers()},status=status.HTTP_200_OK)
    

class TeacherView(APIView):
    def get(self, request):
        username=request.GET.get('username')
        teacher = TeacherSerializer(Teacher.objects.get(user__username=username),many=False).data
        return Response({'status':'success','teacher':teacher},status=status.HTTP_200_OK)
    
class AdminJob(APIView):
    def get(self, request):
        return Response({'status':'success','jobs':get_all_jobs(request)},status=status.HTTP_200_OK)
    
    def post(self, request):
        job = JobSerializer(data=request.data)
        if job.is_valid():
            job.save() 
        else:
            return Response({'status':'error','error':str(job.errors)},status=status.HTTP_200_OK)

        return Response({'status':'success','jobs':get_all_jobs(request)},status=status.HTTP_200_OK)
    
class UserJobView(APIView):
    def get(self, request):
        print(request.data)
        try:
            job = JobSerializer(Job.objects.get(user=request.user,id=request.GET.get('job_id')),many=False).data
        except ObjectDoesNotExist:
            return Response({'status':'error','error':'Job not found'},status=status.HTTP_200_OK)
        return Response({'status':'success','job':job},status=status.HTTP_200_OK)
    
    def post(self, request):
        job = JobSerializer(data=request.data)
        if job.is_valid():
            job.save() 
        else:
            return Response({'status':'error','error':str(job.errors)},status=status.HTTP_200_OK)

        return Response({'status':'success','jobs':get_all_jobs(request)},status=status.HTTP_200_OK)
    
class JobView(APIView):
    def get(self, request):
        job = JobSerializer(Job.objects.get(id=request.GET.get('job_id'),is_deleted=False),many=False).data
        return Response({'status':'success','job':job},status=status.HTTP_200_OK)
    
    def post(self, request):
        job = JobSerializer(data=request.data)
        if job.is_valid():
            job.save() 
        else:
            return Response({'status':'error','error':str(job.errors)},status=status.HTTP_200_OK)

        return Response({'status':'success','jobs':get_all_jobs(request)},status=status.HTTP_200_OK)
    
class JobsList(APIView):
    def get(self, request):
        jobs = JobSerializer(Job.objects.filter(is_deleted=False),many=True).data
        return Response({'status':'success','jobs':jobs},status=status.HTTP_200_OK)
    
    def post(self, request):
        job = JobSerializer(data=request.data)
        if job.is_valid():
            job.save() 
        else:
            return Response({'status':'error','error':str(job.errors)},status=status.HTTP_200_OK)

        return Response({'status':'success','jobs':get_all_jobs(request)},status=status.HTTP_200_OK)
    