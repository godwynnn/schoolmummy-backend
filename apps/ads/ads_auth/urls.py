from django.contrib import admin
from django.urls import path, include, re_path
from django.contrib import admin
from django.conf import settings
from django.conf.urls.static import static
from django.shortcuts import render, get_object_or_404
from django.views.static import serve
from . import views as account_views


urlpatterns = [
    path('login/', account_views.Login.as_view(), name='ads_login'),
    path('logout', account_views.Logout.as_view(), name='ads_logout'),
    path('forgot-password', account_views.ForgotPassword.as_view(), name='forgot_password'),
    path('update-profile', account_views.UpdateProfile.as_view(), name='update_profile'),
    path('change-password', account_views.ChangePassword.as_view(), name='change_password'),
    path('confirm-email/<str:email>/<str:code>/<str:hand_shake>', account_views.ChangePassword.as_view(), name='confirm_email'),

] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
 
urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)