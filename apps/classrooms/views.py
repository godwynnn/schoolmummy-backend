from django.shortcuts import render

# Create your views here.


import calendar
import math
from django.core.paginator import Paginator, PageNotAnInteger, EmptyPage
from django.shortcuts import render, redirect
from django.core.exceptions import ObjectDoesNotExist
from django.db import utils
from django.contrib import auth
from rest_framework.permissions import IsAuthenticated,AllowAny
from django.template.loader import render_to_string
from django.shortcuts import get_object_or_404
from django.views.generic.edit import FormView
from django.contrib import messages
from django.http import HttpResponse, JsonResponse
from django.views import View
from django.views.generic.base import TemplateView
from django.http import HttpResponseRedirect
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from apps.academy.models import Modules, Topics
from apps.account.email_sender import EmailSender
from apps.account.threads import EmailThread
from apps.classrooms.serializers import ClassroomAssignmentSerializer, MessageSerializer, ModuleSerializer
from apps.instructor.models import Teacher
from apps.pay.models import PartnerCommisions
from apps.student.models import StudentCourses
from apps.student.serializers import CategorySerializer, CourseSerializer
from .models import *
from django.contrib.auth.hashers import make_password, check_password
from django.contrib.auth import login, logout
from django.utils.crypto import get_random_string
from sms import settings
from apps.authentication.models import User
from rest_framework.response import Response
from rest_framework.views import APIView, status

class CustomLoginRequiredMixin(LoginRequiredMixin):
    redirect_field_name = 'go_to'


def contextObj(request):

    data = {}
    return data


class ClassRoom( APIView):
    def get(self, request):
        html = 'classrooms/students/classroom.html'

        context = contextObj(request)
        try:
            classroom_id = request.GET.get('id')
            classroom = ClassRooms.objects.get(id=classroom_id)
            if classroom.instructor == request.user:
                html = 'classrooms/instructors/classroom.html'
            else:
                try:
                    StudentCourses.objects.get(user=request.user,classroom=classroom)    
                    html = 'classrooms/students/classroom.html'
                       
                except ObjectDoesNotExist:
                    context['unauthorized'] = True
                    context['title'] = "Not a member of this classroom | algoridm Academy"            
                    return render(request, html, context)

        except ObjectDoesNotExist:
            messages.error(
                request, message="Ooops! Class not found")
            context['classroom'] = False
            context['title'] = "Not found | algoridm Academy"

            return render(request, html, context)

        context['classroom'] = classroom
        course = classroom.course
        modules = Modules.objects.filter(course=course)
        participants = StudentCourses.objects.filter(classroom=classroom)
        topics = Topics.objects.filter(module__course=course)
        context['course'] = course
        context['participants'] = participants
        context['modules'] = modules
        context['topics'] = topics
        context['title'] = f"{classroom.course.name} - Classroom | algoridm Academy"  
        return render(request, html, context)


class ClassMessgages(APIView):
    serializer_class=MessageSerializer
    permission_classes = ([IsAuthenticated])


    def get(self,request):

        term = Term.objects.get(is_current = True)
        classroom_class = request.GET.get('classroom_class')
        school_id = request.GET.get('school_id')
        campus_id = request.GET.get('campus_id')
        messages  = Messages.objects.filter(classroom_class=classroom_class, school = school_id, campus=campus_id, term = term)
        messages = MessageSerializer(messages,many=True).data
        return Response({'status':'success','messages':messages}, status=status.HTTP_200_OK)
    

    def post(self,request):
        term = Term.objects.get(is_current = True)
        message  = MessageSerializer(data=request.POST)
        if message.is_valid():
            message = message.save()
            message.term = term
            message.save()
            messages  = Messages.objects.filter(classroom_class=message.classroom_class, school = message.school, campus=message.campus, term = message.term)
            messages = MessageSerializer(messages,many=True).data
            return Response({'status':'success','messages':messages}, status=status.HTTP_200_OK)
        else:
            return Response({'status':'error','error':'Invalid data'}, status=status.HTTP_400_BAD_REQUEST)


class ClassRoomDashboard( APIView):
    def get(self, request):
        html = 'classrooms/students/classroom.html'

        context = contextObj(request)
        try:
            classroom_id = request.GET.get('id')
            classroom = ClassRooms.objects.get(id=classroom_id)
            if classroom.instructor == request.user:
                html = 'classrooms/instructors/classroom.html'
            else:
                try:
                    StudentCourses.objects.get(user=request.user,classroom=classroom)    
                    html = 'classrooms/students/classroom.html'
                       
                except ObjectDoesNotExist:
                    context['unauthorized'] = True
                    context['title'] = "Not a member of this classroom | algoridm Academy"            
                    return render(request, html, context)

        except ObjectDoesNotExist:
            messages.error(
                request, message="Ooops! Class not found")
            context['classroom'] = False
            context['title'] = "Not found | algoridm Academy"

            return render(request, html, context)

        context['classroom'] = classroom
        course = classroom.course
        modules = Modules.objects.filter(course=course)
        participants = StudentCourses.objects.filter(classroom=classroom)
        topics = Topics.objects.filter(module__course=course)
        context['course'] = course
        context['participants'] = participants
        context['modules'] = modules
        context['topics'] = topics
        context['title'] = f"{classroom.course.name} - Classroom | algoridm Academy"  
        return render(request, html, context)


class ClassroomModules( APIView):

    def get(self, request):
        html = 'classrooms/instructors/curriculum.html'
        data = {}
        context = contextObj(request)
        classroom_id = request.GET.get('classroom_id')
        classroom = ClassRooms.objects.get(id=classroom_id)
        course = classroom.course
        modules = Modules.objects.filter(course=course,level=classroom.level)
        topics = Topics.objects.filter(module__course=course)
        context['course'] = course
        context['modules'] = modules
        context['topics'] = topics

        serialized_modules = ModuleSerializer(modules,many=True).data
        modules = render_to_string(html,context)
        data['modules'] = modules
        data['serialized_modules'] = serialized_modules
        data['success'] = True
        try:
            context['title'] = f"{course.name} | algoridm Academy"
        except AttributeError:
            pass
        return Response(data=data)


class ClassroomAssignmentsView( APIView):

    def get(self, request):
        html = 'classrooms/instructors/assignments.html'
        data = {}
        context = contextObj(request)
        classroom_id = request.GET.get('classroom_id')
        classroom = ClassRooms.objects.get(id=classroom_id)
        course = classroom.course
        assignments = ClassroomAssignments.objects.filter(classroom=classroom)
        context['assignments'] = assignments
        serialized_assignments = ClassroomAssignmentSerializer(assignments,many=True).data
        html_assignments = render_to_string(html,context)
        data['html_assignments'] = html_assignments
        data['assignments'] = serialized_assignments
        data['success'] = True
        try:
            context['title'] = f"{course.name} | algoridm Academy"
        except AttributeError:
            pass
        return Response(data=data)


