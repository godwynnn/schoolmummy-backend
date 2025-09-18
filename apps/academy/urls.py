from django.contrib import admin
from django.urls import path, include, re_path
from django.contrib import admin
from django.conf import settings
from django.conf.urls.static import static
from django.shortcuts import render, get_object_or_404
from django.views.static import serve
from .views import *


urlpatterns = [
    path('classes', ClassesView.as_view(), name='academy_classes'),
    path('sections', SectionsView.as_view(), name='academy_sections'),
    path('schools', SchoolsView.as_view(), name='academy_schools'),
    path('subjects', SubjectsView.as_view(), name='academy_subjects'),
    path('terms', TermsView.as_view(), name='academy_terms'),
    path('user/schools', SchoolView.as_view(), name='admin_school'),
    path('feedback', FeedbackView.as_view(),),

    path('student-profile', StudentProfileView.as_view(), name='academy_student_profile'),
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
 
urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)