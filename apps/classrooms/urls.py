from django.contrib import admin
from django.urls import path, include, re_path
from django.contrib import admin
from django.conf import settings
from django.conf.urls.static import static
from django.shortcuts import render, get_object_or_404
from django.views.static import serve
from . import views as cviews


urlpatterns = [


    path('classroom', cviews.ClassRoomDashboard.as_view(),
         name='classroom_dashboard'),
    path('classroom-message', cviews.ClassMessgages.as_view(),
         name='classroom_messages'),
    path('classroom-modules', cviews.ClassroomModules.as_view(),
         name='classroom_modules'),

    path('classroom-assigments', cviews.ClassroomAssignmentsView.as_view(),
         name='classroom_assignments'),

] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
