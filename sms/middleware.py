from datetime import datetime
from django.http import JsonResponse
from django.shortcuts import redirect, render
from django.urls import reverse
from django.core.exceptions import ObjectDoesNotExist
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.utils.decorators import method_decorator
from apps.academy.models import Campus, Profile, School
from apps.student.models import Applications, Student
from apps.accounts.views import CustomLoginRequiredMixin

IGNORE_PATHS = ['media','admin','maintenance-mode','expired','login','sign-up','logout']


def ignore_path(request,paths):
    for path in paths:
        if path in request.path:
            return True
    return False
# @method_decorator(login_required,name='check_status')
# class CheckAppPath(CustomLoginRequiredMixin):
#     def __init__(self, get_response):
#         self.get_response = get_response

#     def check_status(self,request):
#         # if request.path != '/':
#         #     return JsonResponse({'error':'Unauthorized request'})
#         return self.response        

#     def __call__(self, request):        
#         self.response = self.get_response(request)
#         self.request = request
#         return self.check_status(request)


@method_decorator(login_required,name='check_status')
class CheckStudentStatus(CustomLoginRequiredMixin):
    def __init__(self, get_response):
        self.get_response = get_response

    def check_status(self,request):


        if str(request.path).startswith('/student'):
            try:
                student = Student.objects.get(user = request.user)
                return self.response
            except ObjectDoesNotExist:
                try:
                    application = Applications.objects.get(user = request.user,is_admitted = True)
                    return self.response
                except ObjectDoesNotExist:
                    messages.error(request,"You need to apply before accessing this webapp") 
                    return redirect(f"{reverse('student_apply')}") 


    def __call__(self, request):        
        self.response = self.get_response(request)
        self.request = request
        ignore_paths_list =  ['apply','application']+IGNORE_PATHS

        if ignore_path(request,ignore_paths_list):
            return self.response      
        if str(request.path).startswith('/student'):
            return self.check_status(request)
        else:
            return self.response


@method_decorator(login_required,name='check_status')
class CheckProfileStatus(CustomLoginRequiredMixin):
    def __init__(self, get_response):
        self.get_response = get_response

    def check_status(self,request):
        try:
            profile = Profile.objects.get(user=request.user)
            if profile.is_owner:
                try:
                    school = School.objects.get(user = request.user)
                
                    campus = Campus.objects.filter(school = school).exists()
                    if campus:
                        pass
                    else:
                        return redirect('add_campus')
      
                except ObjectDoesNotExist:
                    return redirect('create_school')
        except ObjectDoesNotExist:
            return redirect('choose_profile')        
        return self.response


    def __call__(self, request):        
        self.response = self.get_response(request)
        self.request = request
        ignore_paths_list = IGNORE_PATHS + ['choose-profile','create-school','add-campus']   
        if ignore_path(request,ignore_paths_list):
            return self.response 
        return self.check_status(request)


  