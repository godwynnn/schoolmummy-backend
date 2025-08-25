import threading
from rest_framework.views import APIView,status
from rest_framework.response import Response
from django.shortcuts import render, redirect
from django.core.exceptions import ObjectDoesNotExist
from rest_framework.permissions import IsAuthenticated,AllowAny
from apps.academy.models import Campus, School
from apps.instructor.models import Teacher, TeacherCampusProfile, TeacherClassProfile, TeacherSchoolProfile
from apps.job.models import Job, JobApplication
from apps.job.serializer import JobApplicationSerializer, JobSerializer, TeacherSerializer
from django.conf import settings
from django.template.loader import render_to_string

from apps.utils.email_sender import resend_sendmail


def get_all_teachers():
    teachers =TeacherSerializer(Teacher.objects.filter(is_deleted=False), many=True).data
    return teachers

def get_all_jobs(request):
    jobs =JobSerializer(Job.objects.filter(user=request.user,is_deleted=False), many=True).data
    return jobs


class Teachers(APIView):
    permission_classes=()
    authentication_classes =()
    def get(self, request):
        return Response({'status':'success','teachers':get_all_teachers()},status=status.HTTP_200_OK)
    

class TeacherView(APIView):
    permission_classes=()
    authentication_classes =()
    def get(self, request):
        username=request.GET.get('username').lower()
        try:
            teacher = TeacherSerializer(Teacher.objects.get(user__username=username),many=False).data
            return Response({'status':'success','teacher':teacher},status=status.HTTP_200_OK)
        except ObjectDoesNotExist:
            return Response({'status':'error','error':'Profile not found'},status=status.HTTP_404_NOT_FOUND)
    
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
    
class UserJobsView(APIView):
    def get(self, request):

        jobs = JobSerializer(Job.objects.filter(user=request.user,is_deleted=False),many=True).data
        return Response({'status':'success','jobs':jobs},status=status.HTTP_200_OK)
    
    
class JobView(APIView):
    permission_classes=()
    authentication_classes=()
    def get(self, request):
        job_id=request.GET.get('job_id')
        job = JobSerializer(Job.objects.get(id=job_id,is_deleted=False),many=False).data
        if request.user.is_authenticated:
            try:
                job['teacher_application'] = JobApplicationSerializer(JobApplication.objects.get(id=job_id,teacher__user=request.user),many=False).data
            except Exception:
                pass
        return Response({'status':'success','job':job},status=status.HTTP_200_OK)
    
class TeacherJobApplicationsView(APIView):

    def get(self, request):
        applications = JobApplication.objects.filter(teacher__user=request.user,is_deleted=False)
        serialized_applications = JobApplicationSerializer(applications,many=True).data
        application_jobs = []
        for application in applications:
            application_jobs.append(application.job)
        serialized_jobs = JobSerializer(application_jobs,many=True).data
        return Response({'status':'success','applications':serialized_applications,'jobs':serialized_jobs},status=status.HTTP_200_OK)
    

class CreateJobView(APIView):

    def post(self, request):
        job = JobSerializer(data=request.data)
        if job.is_valid():
            job.save() 
        else:
            return Response({'status':'error','error':str(job.errors)},status=status.HTTP_200_OK)

        return Response({'status':'success','jobs':get_all_jobs(request)},status=status.HTTP_200_OK)


class Apply(APIView):
    def post(self, request):
        request.data['teacher'] =Teacher.objects.get(user = request.user).id
        application = JobApplicationSerializer(data=request.data)
        if application.is_valid():
            application.save() 
        else:
            return Response({'status':'error','error':str(application.errors)},status=status.HTTP_200_OK)

        return Response({'status':'success',},status=status.HTTP_200_OK)
    
class JobsList(APIView):
    permission_classes=()
    authentication_classes=()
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
    


class AdminRespondToJob(APIView):
    permission_classes=([IsAuthenticated])

    def post(self,request):
        action = request.data['action']
        campus_id = request.data['campus_id']
        teacher_id = request.data['teacher_id']
        school_id = request.data['school_id']
        application_id = request.data['application_id']
        job_id = request.data['job_id']
        application = JobApplication.objects.get(id=application_id, job=job_id,teacher=teacher_id)

        school = School.objects.get(id=school_id)
        teacher = Teacher.objects.get(id=teacher_id)
        if action == 'accept':
            try:
                application.is_accepted = True
                application.is_rejected = False
                application.save()                
                teacher_school_profile = TeacherSchoolProfile.objects.get_or_create(teacher = teacher, school= school,is_deleted=False )[0]           
                TeacherClassProfile.objects.filter(campus=campus_id,teacher=teacher_school_profile.teacher).delete()
                TeacherCampusProfile.objects.filter(campus=campus_id,teacher=teacher_school_profile.teacher).delete()
                campus = Campus.objects.get(id=campus_id)
                TeacherCampusProfile.objects.get_or_create(teacher=teacher_school_profile.teacher, campus=campus, school=teacher_school_profile.school,is_deleted=False )
                application_accepted_email_template = 'job/application_accepted_email.html'
                context = {}
                context['teacher'] = teacher.user        
                context['school'] = school        
                context['url'] = f'{settings.HOST_URL}/teacher/school/{school.pk}'
                message = render_to_string(application_accepted_email_template,context)
                subject= "Application Accepted - SchoolMummy"
                threading.Thread(target=resend_sendmail,args=(subject, [teacher.user.email], message,)).start()   
            except Exception as e:
                return Response({'status':'error','error':str(e)})
        elif action == 'reject':
            application = JobApplication.objects.get(id=application_id, job=job_id,teacher=teacher_id)
            application.is_rejected = True
            application.is_accepted = False
            application.save()
            application_accepted_email_template = 'job/application_rejected_email.html'
            context = {}
            context['school'] = school        
            context['teacher'] = teacher.user        
            context['url'] = f'{settings.HOST_URL}/teacher/school/{school.pk}'
            message = render_to_string(application_accepted_email_template,context)
            subject= "Application Update - SchoolMummy"
            threading.Thread(target=resend_sendmail,args=(subject, [teacher.user.email], message,)).start()   
        return Response({'status':'success','application':JobApplicationSerializer(application,many=False).data})
    
