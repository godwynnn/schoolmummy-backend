from django.shortcuts import render

# Create your views here.


import calendar
import math
from django.core.paginator import Paginator, PageNotAnInteger, EmptyPage
from django.shortcuts import render, redirect
from django.core.exceptions import ObjectDoesNotExist
from django.db import utils
from django.contrib import auth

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
from apps.accounts.email_sender import EmailSender
from apps.accounts.threads import EmailThread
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


    def get(self,request):
        class_id = request.GET.get('classroom_id')
        loaded_message_ids = request.query_params.getlist('loaded_message_ids[]')
        messages  = list(Messages.objects.filter(classroom__id=class_id).exclude(id__in=loaded_message_ids))
        context = contextObj(request)
        data =  {}
        data['success'] = True  
        context['user'] = request.user  
        context['messages'] = messages      
        html_messages = render_to_string('classrooms/students/class_messages.html',context)
        data['html_messages'] = html_messages
        for message in messages:
            loaded_message_ids.append(message.id)
        data['messages'] = MessageSerializer(messages,many=True).data

        data['loaded_message_ids'] = loaded_message_ids
        return Response(data = data)
    

    def post(self,request):
        message  = MessageSerializer(data=request.POST)
        data = {}
        context = contextObj(request)
        if message.is_valid():
            message.save()
            serialized_message = MessageSerializer(message.instance).data
            message = Messages.objects.get(id=message.instance.id)
            data =  {}
            data['success'] = True  
            context['user'] = request.user  
            context['message'] = message   
            html_message = render_to_string('classrooms/students/class_message.html',context)
            data['html_message'] = html_message
            data['message'] = serialized_message
        else:
            data['error'] = True
        return Response(data=data)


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


