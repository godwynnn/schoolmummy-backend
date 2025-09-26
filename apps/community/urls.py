from django.contrib import admin
from django.urls import path, include, re_path
from django.contrib import admin
from django.conf import settings
from django.conf.urls.static import static
from django.shortcuts import render, get_object_or_404
from django.views.static import serve
from .views import *


urlpatterns = [
    path('status',Statuses.as_view(),name=''),
    path('all-status',AllStatuses.as_view(),name=''),
    path('get-status',GetStatus.as_view(),name=''),
    path('user-all-status',UserAllStatuses.as_view(),name=''),
    path('comments',CommentsView.as_view(),name=''),
    path('replies',RepliesView.as_view(),name=''),
    path('react',React.as_view(),name=''),
    path('view',View.as_view(),name=''),

] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
 
urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)