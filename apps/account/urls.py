from django.urls import path
from django.conf import settings
from django.conf.urls.static import static
from . import views as account_views


urlpatterns = [
    path('plan', account_views.PlanView.as_view()),
    path('professional-profile', account_views.ProfessionalProfileView.as_view()),
    path('professional', account_views.UserProfessionalProfileView.as_view()),
    path('professional/check-username', account_views.CheckUsername.as_view()),
    path('invoices',account_views.InovicesView.as_view(),name='invoices'),

] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
 
urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)