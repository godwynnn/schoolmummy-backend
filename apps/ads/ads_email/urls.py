from django.contrib import admin
from django.urls import path, include, re_path
from django.contrib import admin
from django.conf import settings
from django.conf.urls.static import static
from django.shortcuts import render, get_object_or_404
from django.views.static import serve
from . import views as ads_email_views


urlpatterns = [

    # path('programs', ads_views.ads.as_view(), name='adss'),
     path('', ads_email_views.Dashboard.as_view(), name='ads_email_dashboard'),
    path('dashboard', ads_email_views.Dashboard.as_view(), name='ads_email_dashboard'),
    
    path('create', ads_email_views.CreateEmail.as_view(), name='ads_email_create_email'),

] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
 
urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)