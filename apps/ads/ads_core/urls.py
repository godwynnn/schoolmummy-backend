from django.contrib import admin
from django.urls import path, include, re_path
from django.contrib import admin
from django.conf import settings
from django.conf.urls.static import static
from django.shortcuts import render, get_object_or_404
from django.views.static import serve
from . import views as ads_views


urlpatterns = [

    # path('programs', ads_views.ads.as_view(), name='adss'),
     path('', ads_views.Dashboard.as_view(), name='ads_dashboard'),
    path('dashboard', ads_views.Dashboard.as_view(), name='ads_dashboard'),
    path('expired', ads_views.WebsiteExpired.as_view(), name='ads_expired'),
    path('maintenance-mode', ads_views.MaintenanceMode.as_view(), name='ads_maintenance_mode'),
    path('setup-website', ads_views.SetupWebsite.as_view(), name='ads_setup_website'),
    path('my-websites', ads_views.MyWebsites.as_view(), name='ads_my_websites'),
    path('api/website_status', ads_views.WebsiteStatus.as_view(), name='ads_website_status'),
    path('website/<str:website_id>', ads_views.WebsiteDetails.as_view(), name='website_details'),
    path('website/milestone/pay/<int:milestone_id>', ads_views.MilestonePayment.as_view(), name='make_milestone_payment'),
    path('website/addon/pay/<int:addon_id>/<str:website_id>', ads_views.AddonPayment.as_view(), name='make_addon_payment'),
    path('website/service/pay', ads_views.ServicePayment.as_view(), name='make_website_payment'),

] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
 
urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)