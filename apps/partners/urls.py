from django.contrib import admin
from django.urls import path, include, re_path
from django.contrib import admin
from django.conf import settings
from django.conf.urls.static import static
from django.shortcuts import render, get_object_or_404
from django.views.static import serve
from . import views as partners_views


urlpatterns = [

    path('programs', partners_views.Partner.as_view(), name='partners'),
    path('', partners_views.PartnerDashboard.as_view(), name='partner_dashboard'),
    path('students', partners_views.PartnerStudents.as_view(), name='partner_students'),
    # path('partners/register', partners_views.RegisterPartner.as_view(), name='register_partner'),

] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
 
urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)