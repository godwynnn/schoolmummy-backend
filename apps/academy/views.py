import base64
import os
import re
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated,AllowAny
from rest_framework.views import APIView,status
from rest_framework.response import Response
from django.core.exceptions import ObjectDoesNotExist

from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin

from apps.academy.serializers import ClassSerializer, SchoolSerializer, SectionSerializer, StudentSchoolProfileSerializer, SubjectSerializer, TermSerializer
from apps.authentication.models import Profile
from apps.instructor.models import TeacherSchoolProfile
from apps.student.models import StudentSchoolProfile
from .models import *
from sms import settings


def get_admin(request):
    admin = Profile.objects.get(user=request.user,is_admin = True)
    return admin

class AdminCheck():
    
    def __init__(self) -> None:
        pass

    def dispatch(self,request, *args, **kwargs):
        try:
            self.admin = get_admin
            try:
                self.school = School.objects.get(user=request.user)
            except ObjectDoesNotExist:
                self.school = False
            return super().dispatch(request, *args, **kwargs)        
        except ObjectDoesNotExist:
            messages.error(request,"You do not have teacher profile which is required to access the page you requested")
            return PermissionDenied().dispatch(request)    


def create_pdf(html:str):
    image_paths = ""
    image_paths += ""
    # print(image_paths)
    old_paths = image_paths
    for image_path in image_paths:
        # print(image_path)
        ext = image_path.split('.')[-1]
        old_path = image_path
        image_path = os.path.normpath(image_path)
        image_path = str(image_path).replace('\\media\\','')
        image_path = str(image_path).replace('media\\','')        
        image_path = os.path.normpath(image_path)
        # print(image_path)

        # image_path = '../'+image_path
        with open( os.path.normpath(os.path.join(settings.MEDIA_ROOT,image_path)), 'rb') as f:
            base64_png = f'data:image/{ext};base64, ' + base64.b64encode(f.read()).decode('ascii')
        html = html.replace(old_path, base64_png)
    # print(image_paths,old_paths)
    hti = Html2Image(size=(210*20,297*20))
    image = hti.screenshot(html_str= html,)
    image_path = image[0]
    image = Image.open(image_path)
    # image.save(fp='new.png', quality=1)

    pdf_bytes = img2pdf.convert(image.filename) 
    # os.remove(image_path)
    return pdf_bytes




class CustomLoginRequiredMixin(LoginRequiredMixin):
    redirect_field_name = 'go_to'


def get_redirect_url(request):
    return request.META['QUERY_STRING']


class ClassesView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def get(self, request):
        classes =ClassSerializer(Class.objects.all(),many=True).data
        return Response({'status':'success','classes':classes},status=status.HTTP_200_OK)



class SectionsView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def get(self, request):
        classes =SectionSerializer(Section.objects.all(),many=True).data
        return Response({'status':'success','sections':classes},status=status.HTTP_200_OK)
    

class SubjectsView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def get(self, request):
        subjects =SubjectSerializer(Subject.objects.all(),many=True).data
        return Response({'status':'success','subjects':subjects},status=status.HTTP_200_OK)
    

class SchoolsView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def get(self, request):
        schools =SchoolSerializer(School.objects.all(),many=True).data
        return Response({'status':'success','schools':schools},status=status.HTTP_200_OK)
    
class TermsView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def get(self, request):
        terms =TermSerializer(Term.objects.all(),many=True).data
        return Response({'status':'success','terms':terms},status=status.HTTP_200_OK)



class StudentProfileView(APIView):
    permission_classes = ([IsAuthenticated])

    def get(self, request):
        student_profile_id = request.GET.get('student_profile_id', None)
        school_id = request.GET.get('school_id', None)
        if not student_profile_id or not school_id:
            return Response({'status':'error', 'error':'Missing required parameters'}, status=status.HTTP_400_BAD_REQUEST)
        user_profile = Profile.objects.get(user=request.user)
        if user_profile.is_admin:
            try:
                admin_school = School.objects.get(user=request.user, id=school_id)
            except ObjectDoesNotExist:
                return Response({'status':'error', 'error':'You are not authorized to perform this action'},status=status.HTTP_403_FORBIDDEN)
        else:
            try:
                teacher_school_profile = TeacherSchoolProfile.objects.get(teacher__user = request.user, school = school_id,is_deleted=False)
            except ObjectDoesNotExist:
                return Response({'status':'error', 'error':'You are not authorized to perform this action'},status=status.HTTP_403_FORBIDDEN)
        try:
            student_profile = StudentSchoolProfile.objects.get(id=student_profile_id, is_deleted=False)
            student_data = StudentSchoolProfileSerializer(student_profile).data
            return Response({'status':'success','student_profile':student_data},status=status.HTTP_200_OK)
        except ObjectDoesNotExist:
            return Response({'status':'error','error':'Student profile not found'},status=status.HTTP_404_NOT_FOUND)