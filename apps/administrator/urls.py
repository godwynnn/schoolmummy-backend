from django.contrib import admin
from django.urls import path, include, re_path
from django.contrib import admin
from django.conf import settings
from django.conf.urls.static import static
from django.shortcuts import render, get_object_or_404
from django.views.static import serve
from .views import *


urlpatterns = [
    path('', Academy.as_view(), name='academy'),

    path('dashboard', Dashboard.as_view(), name='admin_dashboard'),
    path('schools', SchoolView.as_view(), name='admin_school'),
    path('students', StudentView.as_view(), name='admin_students'),
    # path('plan', PlanView.as_view(), name='admin_plan'),
    path('campuses', AdminCampuses.as_view(), name='admin_campuses'),
    path('campuses/<str:id>', AdminCampusDetails.as_view(), name='admin_campus_detail'),
    path('campuses/classes/<str:campus_id>', AdminClasses.as_view(), name='admin_classes'),
    path('campuses/class/<str:class_id>', AdminClassDetails.as_view(), name='admin_class_details'),
    path('campuses/class-content/<str:class_id>', AdminClassContentsView.as_view(), name='admin_class_contents'),
    path('campuses/student/<str:student_id>', AdminStudentProfile.as_view(), name='admin_student_profile'),
    path('join-request',JoinRequestView.as_view(),name='admin_join_request'),
    path('teacher/assign-school',AssignTeacherToSchool.as_view(),name='admin_teacher_assign_school'),
    path('teacher/assign-campus',AssignTeacherToCampus.as_view(),name='admin_teacher_assign_campus'),
    path('teacher/assign-class',AssignTeacherToClass.as_view(),name='admin_teacher_assign_class'),
    path('teacher/assign-subject',AssignSubjectToTeacher.as_view(),name='admin_teacher_assign_subject'),
    path('teacher/remove',RemoveTeacherFromSchool.as_view(),name='admin_teacher_remove'),
    path('remove-student',RemoveStudentFromSchool.as_view()),
    path('make-campus-admin',MakeAdminCampus.as_view(),name='admin_make_campus_admin'),
    path('pins',ReportPinView.as_view(),name='admin_report_pins'),
    path('teacher/invite',InviteTeacherView.as_view(),name='admin_invite_teacher'),
    path('student/reports',StudentReports.as_view(),),
    path('campus-profile',SchoolCampusProfile.as_view(),),

] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
 
urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)