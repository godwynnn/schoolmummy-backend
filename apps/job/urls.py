from django.contrib import admin
from django.urls import path, include, re_path
from django.contrib import admin
from django.conf import settings
from django.conf.urls.static import static
from django.shortcuts import render, get_object_or_404
from django.views.static import serve
from . import views as job_views


urlpatterns = [
    path('teachers', job_views.Teachers.as_view(), name='job_teachers'),
    path('teacher', job_views.TeacherView.as_view(), name='job_teacher'),
    # path('invoices',account_views.InovicesView.as_view(),name='invoices'),

] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
 
urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)