from django.contrib import admin
from django.urls import path, include, re_path
from django.contrib import admin
from django.conf import settings
from django.conf.urls.static import static
from django.shortcuts import render, get_object_or_404
from django.views.static import serve
from . import views as account_views


urlpatterns = [
    path('plan', account_views.PlanView.as_view(), name='login'),
    path('invoices',account_views.InovicesView.as_view(),name='invoices'),

] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
 
urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)