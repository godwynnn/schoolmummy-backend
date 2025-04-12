from django.contrib import admin
from django.urls import path, include, re_path
from django.contrib import admin
from django.conf import settings
from django.conf.urls.static import static
from django.shortcuts import render, get_object_or_404
from django.views.static import serve
from . import views as account_views


urlpatterns = [
    path('login/', account_views.Login.as_view(), name='login'),
    path('profile/change-avatar/', account_views.ChangeAvatar.as_view(), name='change_avatar'),
    path('signup/', account_views.Signup.as_view(), name='signup'),
    path('logout', account_views.Logout.as_view(), name='logout'),
    path('forgot-password', account_views.ForgotPassword.as_view(), name='forgot_password'),
    path('confirm-email/<str:email>/<str:code>/<str:hand_shake>', account_views.ConfirmEmail.as_view(), name='confirm_email'),
    path('change-password', account_views.ChangePassword.as_view(), name='change_password'),
    path('choose-profile', account_views.ChooseProfile.as_view(), name='choose_profile'),
    path('set-profile/<str:profile>', account_views.SetProfile.as_view(), name='set_profile'),

] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
 
urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)