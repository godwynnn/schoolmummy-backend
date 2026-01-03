from rest_framework.views import APIView,status
from rest_framework.response import Response
from django.core.exceptions import ObjectDoesNotExist
from rest_framework.permissions import IsAuthenticated
from apps.account.models import ProfessionalProfile
from apps.instructor.models import TeacherCampusProfile, TeacherClassProfile, TeacherSchoolProfile
from apps.job.models import Job, JobApplication
from apps.job.serializer import JobApplicationSerializer, JobSerializer, ProfessionalProfileSerializer
from django.conf import settings
from django.template.loader import render_to_string

from apps.utils.email_sender import resend_sendmail


def get_all_teachers():
    teachers =ProfessionalProfileSerializer(ProfessionalProfile.objects.filter(is_deleted=False, is_visible=True), many=True).data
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
            teacher = ProfessionalProfileSerializer(ProfessionalProfile.objects.get(username=username),many=False).data
            return Response({'status':'success','teacher':teacher},status=status.HTTP_200_OK)
        except ObjectDoesNotExist:
            return Response({'status':'error','error':'Profile not found'},status=status.HTTP_404_NOT_FOUND)
    
class JobsView(APIView):
    def get(self, request):
        return Response({'status':'success','jobs':get_all_jobs(request)},status=status.HTTP_200_OK)
    
    def post(self, request):
        print(request.data)
        job = JobSerializer(data=request.data, partial = True)
        if job.is_valid():
            job.save(user=request.user) 
        else:
            return Response({'status':'error','error':str(job.errors)},status=status.HTTP_400_BAD_REQUEST)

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
        try:
            job_id=request.GET.get('job_id')
            job = JobSerializer(Job.objects.get(id=job_id,is_deleted=False),many=False).data
            if request.user.is_authenticated:
                try:
                    job['teacher_application'] = JobApplicationSerializer(JobApplication.objects.get(id=job_id,user=request.user),many=False).data
                except Exception:
                    pass
            return Response({'status':'success','job':job},status=status.HTTP_200_OK)
        except Exception as e:
            print("Job 500 error is " + e)
            return Response({'status':'error','error':str(e)},status=status.HTTP_500_INTERNAL_SERVER_ERROR)
 
    
class TeacherJobApplicationsView(APIView):

    def get(self, request):
        applications = JobApplication.objects.filter(user=request.user,is_deleted=False)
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
        application = JobApplicationSerializer(data=request.data, partial = True)
        if application.is_valid():
            application.save(user=request.user) 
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
    


class RespondToJob(APIView):
    permission_classes=([IsAuthenticated])

    def post(self,request):
        action = request.data['action']
        application_id = request.data['application_id']
        job_id = request.data['job_id']
        application = JobApplication.objects.get(id=application_id, job=job_id)
        job = application.job
        school = job.school
        campus = job.campus
        if not school:
            job.delete()
            return Response({'status':'error','error':'Application error'})
        if action == 'accept':
            try:

                try:              
                    teacher_school_profile = TeacherSchoolProfile.objects.get(user = application.user, school= school,is_deleted=False )   
                    return Response({'status':'error','error':'This teacher is already a member of your school'}, status=status.HTTP_400_BAD_REQUEST)
                except ObjectDoesNotExist:
                    pass
                if campus:
                    TeacherClassProfile.objects.filter(campus=campus,user=teacher_school_profile.user).delete()
                    TeacherCampusProfile.objects.filter(campus=campus,user=teacher_school_profile.user).delete()
                    TeacherCampusProfile.objects.get_or_create(user=teacher_school_profile.user, campus=campus, school=teacher_school_profile.school,is_deleted=False )
                application_accepted_email_template = 'job/application_accepted_email.html'
                context = {}
                context['teacher'] = application.user        
                context['school'] = school        
                context['url'] = f'{settings.HOST_URL}/schools/{school.pk}'
                message = render_to_string(application_accepted_email_template,context)
                subject= "Application Accepted - SchoolMummy"
                application.is_accepted = True
                application.is_rejected = False
                application.save()  
                resend_sendmail(subject, [application.user.email], message,) 
            except Exception as e:
                return Response({'status':'error','error':str(e)})
        elif action == 'reject':
            application = JobApplication.objects.get(id=application_id, job=job_id)
            application.is_rejected = True
            application.is_accepted = False
            application.save()
            application_accepted_email_template = 'job/application_rejected_email.html'
            context = {}
            context['school'] = school        
            context['teacher'] = application.user        
            context['url'] = f'{settings.HOST_URL}/schools/{school.pk}'
            message = render_to_string(application_accepted_email_template,context)
            subject= "Application Update - SchoolMummy"
            resend_sendmail(subject, [application.user.email], message)
        return Response({'status':'success','application':JobApplicationSerializer(application,many=False).data})
    
