import base64
from datetime import datetime
import os
import random
import re
import threading
from rest_framework.views import APIView,status
from rest_framework.response import Response
from django.shortcuts import render, redirect
from django.core.exceptions import ObjectDoesNotExist
from django.db import utils
from django.contrib import auth
from django.template.loader import render_to_string
from django.contrib import messages
from rest_framework.permissions import IsAuthenticated,AllowAny
from django.http import HttpResponse, JsonResponse
from django.views import View
from django.views.generic.base import TemplateView
from django.http import HttpResponseRedirect
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.utils.decorators import method_decorator
import json
from apps.academy.models import Campus, Class, Subject
from apps.academy.serializers import CampusSerializer, StudentSchoolProfileSerializer
from apps.administrator.serializers import ReportPinSerializer, ReportSerializer, SchoolSerializer, TeacherCampusProfileSerializer, TeacherInviteSerializer, TeacherSchoolProfileSerializer, TeacherSerializer
from apps.authentication.serializers import UserSerializer
from apps.instructor.models import JoinRequest, Teacher, TeacherCampusProfile, TeacherClassProfile, TeacherSchoolProfile
from apps.instructor.serializer import JoinRequestSerializer
from apps.pay.models import MonthlySubscription
from apps.pay.serializers import MonthlySubscriptionSerializer
from apps.student.models import Report, ReportPin, Score, Student, StudentSchoolProfile
from apps.student.serializers import StudentSerializer
from apps.utils.email_sender import resend_sendmail
from .models import *
from sms import settings
from apps.authentication.models import Profile, User


def get_admin(request):
    admin = Profile.objects.get(user=request.user,is_admin = True)
    return admin


def campus_admin_teacher_or_school_owner_check_decorator(func):
    def wrapper(self, request, *args, **kwargs):
        if request.method == "GET":
            school_id = request.GET.get('school_id')
            campus_id = request.GET.get('campus_id')
        else:
            school_id = request.data['school_id']
            campus_id = request.data['campus_id']
        try:
            school = School.objects.get(id=school_id,user=request.user)
        except ObjectDoesNotExist:
            try:
                teacher_campus_profile = TeacherCampusProfile.objects.get(campus__school = school_id, campus = campus_id, teacher__user = request.user,is_admin=True,is_deleted=False)
            except ObjectDoesNotExist:
                return Response({'status':'error','error':'Unathorized'},status=status.HTTP_400_BAD_REQUEST)
      
        return func(self, request, *args, **kwargs)
    return wrapper


class AdminCheck():
    
    def __init__(self) -> None:
        pass

    def dispatch(self,request, *args, **kwargs):
        try:
            self.admin = get_admin(request)
            return super().dispatch(request, *args, **kwargs)        
        except ObjectDoesNotExist:
            return Response({'error':'Unathorized','status':'error'},status=status.HTTP_400_BAD_REQUEST)


def create_pdf(html:str):
    # image_paths = re.findall('src="(\S+?.png)"', html)
    # image_paths += re.findall('src="(\S+?.jpg)"', html)
    # # print(image_paths)
    # old_paths = image_paths
    # for image_path in image_paths:
    #     # print(image_path)
    #     ext = image_path.split('.')[-1]
    #     old_path = image_path
    #     image_path = os.path.normpath(image_path)
    #     image_path = str(image_path).replace('\\media\\','')
    #     image_path = str(image_path).replace('media\\','')        
    #     image_path = os.path.normpath(image_path)
    #     # print(image_path)

    #     # image_path = '../'+image_path
    #     with open( os.path.normpath(os.path.join(settings.MEDIA_ROOT,image_path)), 'rb') as f:
    #         base64_png = f'data:image/{ext};base64, ' + base64.b64encode(f.read()).decode('ascii')
    #     html = html.replace(old_path, base64_png)
    # # print(image_paths,old_paths)
    # hti = Html2Image(size=(210*20,297*20))
    # image = hti.screenshot(html_str= html,)
    # image_path = image[0]
    # image = Image.open(image_path)
    # # image.save(fp='new.png', quality=1)

    # pdf_bytes = img2pdf.convert(image.filename) 
    # # os.remove(image_path)
    return True
    return pdf_bytes




class CustomLoginRequiredMixin(LoginRequiredMixin):
    redirect_field_name = 'go_to'


def get_redirect_url(request):
    return request.META['QUERY_STRING']


def get_all_schools(request):
        schools = School.objects.filter(user=request.user)
        serialized_schools = SchoolSerializer(schools,many=True).data
        return serialized_schools


def get_all_students(request):
        try:
            campus_id = request.data['campus_id']
            students = Student.objects.filter(campus = campus_id)
        except KeyError:
            school_id = request.data['school_id']
            students = Student.objects.filter(campus__school = school_id)
        serialized_students = StudentSerializer(students,many=True).data
        return serialized_students


class Academy(AdminCheck, TemplateView):

    def get(self, request):
        template = 'base/base.html'
        context = contextObj(request)
        user = request.user
        try:
            context['title'] = 'Dashboard | Algoridm Academy'
        except AttributeError:
            pass

        url = request.GET.get('path')
        if url:
            url =str(url).split('/')
            for name in url:
                url[url.index(name)] = name.capitalize()
            url = ''.join(url)
            try:         
                class_view = globals()[url]
            except KeyError:
                html = '404 error'
                context['html'] = html
                return JsonResponse(context)
            view_instance = class_view()
            return view_instance.get(request)
        return render(request, template, context)


class SchoolView(APIView):
    permission_classes = ([IsAuthenticated])
    def get(self, request):
        return Response({'status':'success','schools':get_all_schools(request)},status=status.HTTP_200_OK)
    
    def post(self,request):
        school = SchoolSerializer(data=request.data)
        if school.is_valid():
            school=school.save()
            return Response({'status':'success','school':SchoolSerializer(school,many=False).data, 'schools':get_all_schools(request)},status=status.HTTP_200_OK)
        else:
            print('Data error')
            return Response({'status':'error','error':str(school.errors)},status=status.HTTP_400_BAD_REQUEST)
        
    def put(self,request):
        school = School.objects.get(id=request.data['school_id'])
        school = SchoolSerializer(instance=school, data=request.data)
        if school.is_valid():
            school.save()
            return Response({'status':'success','schools':get_all_schools(request)},status=status.HTTP_200_OK)
        else:
            print('Data error')
            return Response({'status':'error','error':str(school.errors)},status=status.HTTP_400_BAD_REQUEST)
        

class StudentView(APIView):
    permission_classes = ([IsAuthenticated])

    def get(self, request):
        return Response({'status':'success','students':get_all_students(request)},status=status.HTTP_200_OK)
    
    def post(self,request):

        user = UserSerializer(data=request.data)
        school_initials = ''
        school_name_words = Campus.objects.get(id = request.data['campus']).school.name.strip().split(' ')
        for word in school_name_words:
            school_initials+=word[0]
        current_class = Class.objects.get(id=request.data['current_class'])
        sidn = f'{school_initials}{current_class.index}{str(round(random.random() * 9999999999999999))[:5]}'.lower()
        password = str(round(random.random() * 9999999999999999))[:6]
        request.data['email'] = f'{sidn}@schoolmummy.com'
        request.data['username']= sidn
        request.data['is_active'] = 1
        request.data['password'] = password
        request.data['sidn'] = sidn
        user = UserSerializer(data=request.data)
        if user.is_valid():
            pass
        else:
            return Response({'status':'error','error':str(user.errors)},status=status.HTTP_400_BAD_REQUEST)

        # user.instance.set_password(password)
        user = user.save()
        request.data['user']= user.pk
        request.data['created_by'] = request.user.pk
        request.data['is_admin_created'] = True
        student = StudentSerializer(data=request.data)
        if student.is_valid():
            try:
                student.save()
            except Exception as e:
                user.delete()
                return Response({'status':'error','error':"An error occured. Try again later."},status=status.HTTP_400_BAD_REQUEST)

            student_profile = Profile.objects.get_or_create(user=user)[0]
            student_profile.is_student = True
            student_profile.save()
            student_school_profile = StudentSchoolProfile.objects.get_or_create(student=student.instance, 
                                                                                school=student.instance.campus.school,
                                                                                is_deleted=False, campus=student.instance.campus, current_class=current_class)
            return Response({'status':'success','schools':get_all_schools(request)},status=status.HTTP_200_OK)
        else:
            user.delete()
            return Response({'status':'error','error':str(student.errors)},status=status.HTTP_400_BAD_REQUEST)
        

    def put(self,request):
        student_school_profile = StudentSchoolProfile.objects.get(id=request.data['student_id'], school=request.data['school_id'])
        student = student_school_profile.student
        serialized_student = StudentSerializer(instance = student ,data=request.data)
        serialized_student_profile = StudentSchoolProfileSerializer(instance = student_school_profile ,data=request.data)
        user = student_school_profile.student.user
        serialized_user= UserSerializer(instance = user,data=request.data, partial=True)
        if not serialized_student.is_valid():
            return Response({'status':'error','error':str(serialized_student.errors)},status=status.HTTP_400_BAD_REQUEST)
        if not  serialized_user.is_valid():
            return Response({'status':'error','error':str(serialized_user.errors)},status=status.HTTP_400_BAD_REQUEST)
        if not serialized_student_profile.is_valid():
            return Response({'status':'error','error':str(serialized_student_profile.errors)},status=status.HTTP_400_BAD_REQUEST)
        serialized_student_profile.save()
        serialized_student.save()
        serialized_user.save()
        
        return Response({'status':'success','schools':get_all_schools(request)},status=status.HTTP_200_OK)



class AdminAddCampus(AdminCheck, TemplateView):

    def get(self, request):
        template = 'academy/add_campus.html'
        context = contextObj(request)
        try:
            context['title'] = 'Add campus | Algoridm Academy'
        except AttributeError:
            pass

        html  = render_to_string(template,context,request)
        context['form'] = html
        return JsonResponse(context)
    

    def post(self,request):
        template = 'academy/campus_items.html'
        name = request.POST['campus-name']
        latitude = request.POST['latitude']
        address = request.POST['address']
        context = contextObj(request)
        longitude = request.POST['longitude']
        school = self.school
        campus = Campus.objects.create(school = school,address=address, name = name,latitude = latitude,longitude=longitude)
        campuses = Campus.objects.filter(school = school)
        context['campuses'] = campuses
        html  = render_to_string(template,context,request)
        response = {}
        response['message'] = f'Campus <b>{name} was added successfully'
        response['html'] = html
        response['status'] = 'success'
        return JsonResponse(response)


class AdminCampuses(APIView):

    def get(self, request):
        template = 'academy/campuses.html'
        context = contextObj(request)
        school = self.school
        campuses = Campus.objects.filter(school = school)
        context['campuses'] = campuses

        try:
            context['title'] = 'Campuses | Algoridm Academy'
        except AttributeError:
            pass
        # html  = render_to_string(template,context,request)
        # context['html'] = html
        return render(request, template, context)
    
    def post(self,request):
        campus  = CampusSerializer(data=request.data)
        if campus.is_valid():
            campus = campus.save()
            return Response({'status':'success','campus':CampusSerializer(campus,many=False).data,'schools':get_all_schools(request)},status=status.HTTP_200_OK)
        else:
            return Response({'status':'error','error':campus.errors},status=status.HTTP_200_OK)
        
    @campus_admin_teacher_or_school_owner_check_decorator
    def put(self,request):

        campus = Campus.objects.get(id=request.data['campus_id'],is_deleted = False)
        campus  = CampusSerializer(instance=campus, data=request.data)
        if campus.is_valid():
            campus.save()
            return Response({'status':'success','schools':get_all_schools(request)},status=status.HTTP_200_OK)
        else:
            return Response({'status':'error','error':campus.errors},status=status.HTTP_400_BAD_REQUEST)



class AdminCampusDetails( AdminCheck,TemplateView):

    def get(self, request,id):
        template = 'academy/campus_details.html'
        context = contextObj(request)
        school = self.school
        campus = Campus.objects.get(id=id, school = school)
        context['campus'] = campus
        context['students'] = Student.objects.filter(campus = campus).count()
        context['classes'] = Class.objects.filter(campus = campus).count()
        context['teachers'] = Teacher.objects.filter(campus = campus).count()

        try:
            context['title'] = 'Campus | Algoridm Academy'
        except AttributeError:
            pass
        # html  = render_to_string(template,context,request)
        # context['html'] = html
        return render(request, template, context)


class AdminClasses(AdminCheck, TemplateView):

    def get(self, request,campus_id):
        html = 'academy/classes.html'
        context = contextObj(request)
        school = self.school
        campus = Campus.objects.get(id=campus_id, school = school)
        classes = Class.objects.filter(campus =campus)
        context['title'] = 'Classes | Algoridm Academy'
        context['classes'] = classes
        return render(request, html, context)
    

class AdminClassDetails(AdminCheck, TemplateView):

    def get(self, request, class_id):
        html = 'academy/class.html'
        context = contextObj(request)
        school = self.school
        current_class = Class.objects.get(id =class_id,campus__school = school)
        students = Student.objects.filter(current_class=class_id)
        context['students'] = students
        context['title'] = 'Classes | Algoridm Academy'
        context['class'] = current_class
        return render(request, html, context)
    

class AdminClassContentsView(AdminCheck, TemplateView):

    def get(self, request,class_id):
        template = 'academy/class_contents.html'
        context = contextObj(request)
        try:
            current_class = Class.objects.get(id = class_id,campus__school = self.school)
            context['class'] = current_class
            context['campus'] = current_class.campus
            context['students'] = Student.objects.filter(current_class = class_id)        
        except ObjectDoesNotExist:
            current_class = ''
        html  = render_to_string(template,context,request)
        return JsonResponse({'html':html})

    
class AdminStudentProfile(AdminCheck, TemplateView):

    def get(self, request, student_id):
        html = 'academy/student_profile.html'
        context = contextObj(request)
        school = self.school
        student = Student.objects.get(id=student_id,campus__school = school)
        core_subjects = ['mathematics','english','science','reading','writing','chemistry','biology','quantitative','verbal','government','literature','economics','christian','physics']
        student_scores = Score.objects.filter(student=student)
        core_subject_scores = []
        for score in student_scores:
            for core_sub in core_subjects:
                if core_sub in score.subject.name.lower():
                    core_subject_scores.append(score)
        context['student'] = student
        context['core_subject_scores'] = core_subject_scores
        context['title'] = f'Student profile | {school.name}'
        return render(request, html, context)
    


# class PlanView(APIView):

#     queryset = User.objects.all()
#     permission_classes = ([IsAuthenticated])

#     def get(self,request):

#         plans = ChosenPlan.objects.filter(user=request.user).order_by('date_time_added')
#         plan=''
#         if plans:
#             plan = plans.last()
#             plan = AdminChosenPlanSerializer(plan,many=False).data
#         return Response({'plan':plan,'status':'success'},status=status.HTTP_200_OK)

#     def post(self,request):
#         try:
#             # plan = AdminPlan.objects.get(name=str(request.data['name']).lower())
#             chosen_plan = ChosenPlan.objects.create(user=request.user,name=request.data['name'])
#             serialized_plan = AdminChosenPlanSerializer(chosen_plan,many=False).data
#             return Response({'plan':serialized_plan,'status':'success'},status=status.HTTP_200_OK)
#         except ObjectDoesNotExist:
#             return Response({'status':'error','error':'Plan not found'},status=status.HTTP_200_OK)
  

class JoinRequestView(APIView):

    queryset = User.objects.all()
    permission_classes = ([IsAuthenticated])

    def get(self, request):
        try:
            join_request = JoinRequest.objects.get(id=request.GET.get('id'),school__user = request.user,is_deleted=False)
            serialized_request =  JoinRequestSerializer(join_request,many=False).data
        except ObjectDoesNotExist:
            return Response( {'error':'Request not found', 'status':'error',},status=status.HTTP_404_NOT_FOUND)
        return Response( {'request':serialized_request, 'status':'success',},status=status.HTTP_202_ACCEPTED)

    def post(self, request):
        action = request.data['action']
        join_request = JoinRequest.objects.get(id=request.data['id'],school__user = request.user)
        if action == 'accept':
            join_request.is_accepted = True
            teacher = Teacher.objects.get(user=join_request.user)
            try:
                teacher_school_profile = TeacherSchoolProfile.objects.get(teacher__user =join_request.user, school=join_request.school,is_deleted= False )
                return Response( {'error':'Teacher already added', 'status':'error',},status=status.HTTP_202_ACCEPTED)
            except ObjectDoesNotExist:
                teacher_school_profile = TeacherSchoolProfile.objects.create(teacher = teacher, school=join_request.school )
                join_email_template = 'administrator/join_request_accepted_email.html'
                context = {}
                context['teacher'] = join_request.user        
                context['url'] = f'{settings.HOST_URL}/teacher/school/{join_request.school.id}'
                message = render_to_string(join_email_template,context)
                subject= "Join Request Accepted"
                threading.Thread(target=resend_sendmail,args=(subject, [teacher.user.email], message,)).start()   

        elif action == 'reject':
            join_request.is_rejected = True
            join_email_template = 'administrator/join_request_rejected_email.html'
            context = {}
            context['teacher'] = join_request.user        
            context['url'] = f'{settings.HOST_URL}/teacher/join-school'
            message = render_to_string(join_email_template,context)
            subject= "Join Request Rejected"
            threading.Thread(target=resend_sendmail,args=(subject, [join_request.user.email], message,)).start()    
        join_request.save()
        return Response( {'schools':get_all_schools(request), 'status':'success',},status=status.HTTP_202_ACCEPTED)



class RemoveTeacherFromSchool(APIView):

    permission_classes = ([IsAuthenticated])


    def post(self, request):
        teacher_school_profiles = TeacherSchoolProfile.objects.filter(id=request.data['teacher_id'], school__user = request.user,school_id = request.data['school_id'],is_deleted=False)
        teacher_school_profiles.delete()
        return Response( {'schools':get_all_schools(request), 'status':'success',},status=status.HTTP_202_ACCEPTED)


class RemoveStudentFromSchool(APIView):

    permission_classes = ([IsAuthenticated])


    def post(self, request):
        student_profile = StudentSchoolProfile.objects.get(id=request.data['student_id'])
        if not student_profile.student.is_admin_created:
            return Response( {'error':'You cannot remove this student', 'status':'error',},status=status.HTTP_400_BAD_REQUEST)
        student_school_profile = StudentSchoolProfile.objects.filter(id=request.data['student_id'], school__user = request.user,school = request.data['school_id'],is_deleted=False)
        student_school_profile.update(is_deleted=True)
        return Response( {'status':'success',},status=status.HTTP_202_ACCEPTED)



class AssignTeacherToSchool(APIView):
    permission_classes=([IsAuthenticated])

    def post(self,request):
        school_id = request.data['school_id']
        campus_ids= request.data['campus_ids']
        teacher_id = request.data['teacher_id']
        # class_ids = request.data['class_ids']
        try:
            school = School.objects.get(id=school_id,user=request.user)
            try:
                teacher_school_profile = TeacherSchoolProfile.objects.get(teacher =teacher_id, school=school,is_deleted=False )
                return Response( {'error':'Teacher already assigned to this school', 'status':'error',},status=status.HTTP_202_ACCEPTED)
            except ObjectDoesNotExist:
                TeacherSchoolProfile.objects.filter(school__user = request.user,teacher=teacher_id).delete()
                TeacherCampusProfile.objects.filter(school__user = request.user,teacher=teacher_id).delete()
                try:
                    teacher = Teacher.objects.get(id=teacher_id)
                except ObjectDoesNotExist:
                                return Response({'status':'error','error':'Teacher Profile not found'})
                teacher_school_profile = TeacherSchoolProfile.objects.create(teacher = teacher, school= school)
            
                for campus_id in campus_ids:
                    campus = Campus.objects.get(id=campus_id)
                    teacher_campus_profile = TeacherCampusProfile.objects.get_or_create(teacher=teacher, school=school,is_deleted=False, campus=campus )
                    
        except Exception as e:
            return Response({'status':'error','error':str(e)})
        return Response({'status':'success','schools':get_all_schools(request)})
    

class AssignTeacherToCampus(APIView):
    permission_classes=([IsAuthenticated])

    def post(self,request):
        campus_ids = request.data['campus_ids']
        teacher_id = request.data['teacher_id']
        school_id = request.data['school_id']
        try:
            school = School.objects.get(id=school_id)
            try:
                teacher_school_profile = TeacherSchoolProfile.objects.get(teacher = teacher_id, school= school,is_deleted=False )
            except ObjectDoesNotExist: 
                return Response({'status':'error','error':'Teacher Profile not found for this school'})
            
            exsiting_teacher_campus_profiles = TeacherCampusProfile.objects.filter(teacher=teacher_school_profile.teacher, school=teacher_school_profile.school,is_deleted=False )
            
            TeacherClassProfile.objects.filter(campus__in=campus_ids,teacher=teacher_school_profile.teacher).delete()
            for campus in exsiting_teacher_campus_profiles:
                if campus.id not in campus_ids:
                    campus.delete()
            for campus_id in campus_ids:
                try:
                    campus = Campus.objects.get(id=campus_id)
                    print(teacher_school_profile.teacher, campus, teacher_school_profile.school)
                    TeacherCampusProfile.objects.get_or_create(teacher=teacher_school_profile.teacher, campus=campus, school=teacher_school_profile.school,is_deleted=False )
                except ObjectDoesNotExist:
                   pass 
            # for campus_id in campus_ids:
            #     campus = Campus.objects.get(id=campus_id,school=school_id)
            #     for existing_campus in teacher_school_profile.campuses.all():
            #         if existing_campus.id not in campus_ids:
            #             teacher_school_profile.campuses.remove(existing_campus)
            #     if not campus in teacher_school_profile.campuses.all():
            #         teacher_school_profile.campuses.add(campus)

        except Exception as e:
            return Response({'status':'error','error':str(e)})
        # try:
        #     teacher_school_profile.classes.clear()
        #     for class_id in class_ids:
        #         teacher_school_profile.classes.add(Class.objects.get(id=class_id))
        # except Exception as e:
        #     return Response({'status':'error','error':str(e)})
        return Response({'status':'success','schools':get_all_schools(request)})
    

class MakeAdminCampus(APIView):
    permission_classes=([IsAuthenticated])

    def post(self,request):
        campus_ids = request.data['campus_ids']
        teacher_id = request.data['teacher_id']
        school_id = request.data['school_id']
        try:
            # teacher = Teacher.objects.get(id=teacher_id)
            try:
                teacher_school_profile = TeacherSchoolProfile.objects.get(id = teacher_id, school= school_id )
            except ObjectDoesNotExist: 
                return Response({'status':'error','error':'Teacher Profile not found for this school'})
            
            school_campuses = Campus.objects.filter(school=teacher_school_profile.school)
            for campus in school_campuses:
                if teacher_school_profile.teacher.user in campus.admins.all():
                    campus.admins.remove(teacher_school_profile.teacher.user)
            teacher_campus_profiles = TeacherCampusProfile.objects.filter(teacher=teacher_school_profile.teacher,campus__school=school_id,is_deleted=False)
            for profile in teacher_campus_profiles:
                profile.is_admin = False
                profile.save()
            for campus_id in campus_ids:
                campus = Campus.objects.get(id=campus_id,school=school_id)
                teacher_campus_profile = TeacherCampusProfile.objects.get(teacher=teacher_school_profile.teacher,campus=campus,is_deleted=False)
                teacher_campus_profile.is_admin = True
                teacher_campus_profile.save()
                if not teacher_school_profile.teacher.user in campus.admins.all():
                    campus.admins.add(teacher_school_profile.teacher.user)
        except Exception as e:
            return Response({'status':'error','error':str(e)})
        return Response({'status':'success','schools':get_all_schools(request)})
    

class AssignTeacherToClass(APIView):
    permission_classes=([IsAuthenticated])

    def post(self,request):
        print(request.data)
        teacher_id = request.data['teacher_id']
        class_ids = request.data['class_ids']
        campus_id = request.data['campus_id']
        school_id = request.data['school_id']
        try:
            # teacher = Teacher.objects.get(id=teacher_id)
            try:
                teacher_school_profile = TeacherSchoolProfile.objects.get(teacher = teacher_id, school= school_id,is_deleted=False )
            except ObjectDoesNotExist: 
                return Response({'status':'error','error':'Teacher Profile not found for this teacher'})
            try:
                teacher_campus_profile = TeacherCampusProfile.objects.get(teacher = teacher_school_profile.teacher, school= school_id, campus = campus_id,is_deleted = False )
            except ObjectDoesNotExist: 
                return Response({'status':'error','error':'Campus Profile not found for this teacher'})
        except Exception as e:
            return Response({'status':'error','error':str(e)})
        TeacherClassProfile.objects.filter(campus=campus_id,teacher=teacher_campus_profile.teacher).delete()
        for class_id in class_ids:
            campus_class = Class.objects.get(id=class_id)
            TeacherClassProfile.objects.create(school=teacher_campus_profile.school, campus=teacher_campus_profile.campus,teacher=teacher_campus_profile.teacher,campus_class=campus_class)
        return Response({'status':'success','schools':get_all_schools(request)})



class AssignSubjectToTeacher(APIView):
    permission_classes=([IsAuthenticated])

    def post(self,request):
        teacher_id = request.data['teacher_id']
        subject_ids = request.data['subject_ids']
        class_id = request.data['class_id']
        campus_id = request.data['campus_id']
        school_id = request.data['school_id']
        try:
            # teacher = Teacher.objects.get(id=teacher_id)
            try:
                teacher_school_profile = TeacherSchoolProfile.objects.get(teacher = teacher_id, school= school_id,is_deleted=False )
            except ObjectDoesNotExist: 
                return Response({'status':'error','error':'Teacher Profile not found for this teacher'})
            try:
                teacher_campus_profile = TeacherCampusProfile.objects.get(teacher = teacher_school_profile.teacher, school= school_id, campus = campus_id,is_deleted = False )
            except ObjectDoesNotExist: 
                return Response({'status':'error','error':'Campus Profile not found for this teacher'})
        except Exception as e:
            return Response({'status':'error','error':str(e)})
        teacher_class = TeacherClassProfile.objects.get(campus=campus_id, campus_class=class_id, teacher=teacher_campus_profile.teacher,is_deleted=False)

        try:
            teacher_class.subjects.clear()
            for subject_id in subject_ids:
                teacher_class.subjects.add(Subject.objects.get(id=subject_id))
        except Exception as e:
            return Response({'status':'error','error':str(e)})
        return Response({'status':'success','schools':get_all_schools(request)})





class ReportPinView(APIView):

    queryset = ReportPin.objects.all()
    permission_classes = ([IsAuthenticated])

    @campus_admin_teacher_or_school_owner_check_decorator
    def get(self, request):
        pins = ReportPin.objects.filter(campus=request.GET.get('campus_id'), campus__school = request.GET.get('school_id'), is_used = False)
        serialized_pin =  ReportPinSerializer(pins,many=True).data
        return Response( {'pins':serialized_pin, 'status':'success',},status=status.HTTP_202_ACCEPTED)

    @campus_admin_teacher_or_school_owner_check_decorator
    def post(self, request):
        campus_id = request.data['campus_id']
        number = int(request.data['number'])
        for x in range(number):
            ReportPin.objects.create(campus = Campus.objects.get(id=campus_id))
        pins = ReportPin.objects.filter(campus=campus_id,is_used = False)
        serialized_pin =  ReportPinSerializer(pins,many=True).data
        return Response( {'pins':serialized_pin, 'status':'success',},status=status.HTTP_202_ACCEPTED)



class Dashboard(APIView):

    permission_classes = ([IsAuthenticated])

    def get(self, request):
        join_requests =  JoinRequestSerializer(JoinRequest.objects.filter(school__user= request.user).order_by('-date_time_added'),many=True).data
        teachers = TeacherSchoolProfileSerializer(TeacherSchoolProfile.objects.filter(school__user= request.user,is_deleted=False),many=True).data
        students = StudentSerializer(Student.objects.filter(campus__school__user= request.user,is_deleted=False),many=True).data
        schools = SchoolSerializer(School.objects.filter(user= request.user,is_deleted=False),many=True).data
        dashboard = {}
        dashboard['teacher_join_requests'] = join_requests
        dashboard['students'] = students
        dashboard['teachers'] = teachers
        dashboard['schools'] = schools
        return Response( {'dashboard':dashboard, 'status':'success',},status=status.HTTP_202_ACCEPTED)
    

class InviteTeacherView(APIView):

    queryset = TeacherInvite.objects.all()
    permission_classes = ([IsAuthenticated])

    def get(self, request):
        join_request = JoinRequestSerializer(id=request.data['id'],many=False).data
        return Response( {'request':join_request, 'status':'success',},status=status.HTTP_202_ACCEPTED)


    def post(self,request):

        email = str(request.data['teacher_email']).lower()
        # try:
        #     user = User.objects.get(email=email)
        #     teacher = Teacher.objects.get(user=user)
        # except ObjectDoesNotExist:
        #     return Response( {'status':'error','error':'Teacher with provided email address not found'},status=status.HTTP_404_NOT_FOUND)
        try:
            school_id = request.data['school_id']
            school = School.objects.get(id=school_id,user=request.user)
        except ObjectDoesNotExist:
            return Response( {'status':'error','error':'School not found'},status=status.HTTP_404_NOT_FOUND)
        try:
            TeacherInvite.objects.get(school=school_id,email=email,is_accepted=False,is_rejected=False,is_deleted = False)
            return Response( {'status':'error','error':'You sent an invite already'},status=status.HTTP_400_BAD_REQUEST)
        except ObjectDoesNotExist:

            teacher_invite = TeacherInvite.objects.create(email=email,school=school,invited_by = request.user)
            invite_email_template = 'administrator/teacher_invite_email.html'
            context = {}
            # context['teacher'] = teacher        
            context['school'] = school   
            context['url'] = f'{settings.HOST_URL}/sms/teacher/invite/{teacher_invite.id}'
            message = render_to_string(invite_email_template,context)
            subject= "School Invitation - SchoolMummy"
            threading.Thread(target=resend_sendmail,args=(subject, [email], message,)).start()
            return Response( {'status':'success',},status=status.HTTP_202_ACCEPTED)
        except Exception as e:
            return Response({'status':'error', 'error':str(e)},status=status.HTTP_400_BAD_REQUEST)


class StudentReports(APIView):
    permission_classes = ([IsAuthenticated])

    def get(self,request):
        try:
            student_id = StudentSchoolProfile.objects.get(id=request.GET.get('student_id'))
            reports = ReportSerializer(Report.objects.filter(student_school_profile=student_id),many=True).data
            return Response( {'status':'success','reports':reports},status=status.HTTP_202_ACCEPTED)
        except ObjectDoesNotExist:
            return Response({'status':'error', 'error':'student not found'},status=status.HTTP_400_BAD_REQUEST)

class StudentReport(APIView):
    permission_classes=([IsAuthenticated])

    def put(self,request):
        try:
            report =Report.objects.get(id=request.data['report_id'],student_school_profile = request.data['student_id'])
            report = ReportSerializer(instance = report, data=request.data)
            if report.is_valid():
                report = report.save()
                return Response({'status':'success'}, status=status.HTTP_200_OK)
            else:
                return Response({'status':'error','error':str(report.errors)},status=status.HTTP_400_BAD_REQUEST)
        except ObjectDoesNotExist:
                
                return Response({'status':'error','error':'Report not found'},status=status.HTTP_404_NOT_FOUND)
        


class SchoolCampusProfile(APIView):
    permission_classes = ([IsAuthenticated])

    @campus_admin_teacher_or_school_owner_check_decorator
    def get(self, request):
        try:
            school = School.objects.get(id=request.GET.get('school_id'))
            campus = Campus.objects.get(id=request.GET.get('campus_id'), school=school)
            user_profile = Profile.objects.get(user=request.user)
            serialized_campus_profile = {}
            # if user_profile.is_teacher:
            #     teacher_campus_profile = TeacherCampusProfile.objects.get(campus=campus, is_deleted=False, school=school,teacher__user=request.user)    
            #     serialized_campus_profile = TeacherCampusProfileSerializer(teacher_campus_profile).data
            #     teacher_school_profile = TeacherSchoolProfile.objects.get(teacher=teacher_campus_profile.teacher, school=school,is_deleted=False)
            #     serialized_teacher_school_profile = TeacherSchoolProfileSerializer(teacher_school_profile).data
            #     serialized_campus_profile['school_profile'] = serialized_teacher_school_profile
            # else:
            serialized_campus_profile['campus'] = CampusSerializer(campus).data
            try:
                serialized_campus_profile['school'] = SchoolSerializer(school).data
            except Exception as e:
                print(e)
            return Response({'status':'success','profile':serialized_campus_profile}, status=status.HTTP_200_OK)
        except ObjectDoesNotExist:
            return Response({'status':'error','error':'Campus not found','profile':False}, status=status.HTTP_404_NOT_FOUND)
        