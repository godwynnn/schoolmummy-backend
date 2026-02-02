"""
URL configuration for algoridm project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/4.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path, include, re_path
from django.conf import settings
from django.conf.urls.static import static


urlpatterns = [
    path('ads_admin/', admin.site.urls),
    path('student/',include('apps.student.urls')),
    path('admin/',include('apps.administrator.urls')),
    path('base/',include('apps.base.urls')),
    path('job/',include('apps.job.urls')),
    path('partners/',include('apps.partners.urls')),
    path('auth/',include('apps.authentication.urls')),
    path('pay/',include('apps.pay.urls')),
    path('academy/',include('apps.academy.urls')),
    path('account/',include('apps.account.urls')),
    path('teacher/',include('apps.instructor.urls')),
    path('community/',include('apps.community.urls')),
    path('classroom/',include('apps.classrooms.urls')),
    path('attendance/',include('apps.attendance.urls')),
    path('cbt/',include('apps.cbt.urls')),
    path('ai/',include('apps.ai.urls')),
    path('staffs/',include('apps.staff.urls')),
    path('parent/',include('apps.parents.urls')),
    re_path(r'^oauth/', include('drf_social_oauth2.urls', namespace='drf'))

] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
 
urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
admin.site.site_header =  "Algoridm platforms | Admin"
admin.site.site_title = "Algoridm platforms | Admin"
admin.site.index_title = "Welcome to Algoridm Plaforms Admin"
