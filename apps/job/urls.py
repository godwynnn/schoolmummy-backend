from django.urls import path
from django.conf import settings
from django.conf.urls.static import static
from . import views as job_views


urlpatterns = [
    path('teachers', job_views.Teachers.as_view(), name='job_teachers'),
    path('teacher', job_views.TeacherView.as_view(), name='job_teacher'),
    path('applications', job_views.TeacherJobApplicationsView.as_view(), name='teacher_job_applications'),
    path('jobs', job_views.JobsView.as_view(), name='admin_create_job'),
    path('parent', job_views.ParentCreateJobView.as_view()),
    path('parent/status', job_views.ParentJobApplicationStatusView.as_view()),
    path('user/detail',job_views.UserJobView.as_view(),name='job'),
    path('user/jobs',job_views.UserJobsView.as_view(),name='jobs'),
    path('detail',job_views.JobView.as_view(),name='job'),
    path('apply',job_views.Apply.as_view(),name='job_apply'),
    path('respond',job_views.RespondToJob.as_view(),name='job_admin_accept'),
    path('list',job_views.JobsList.as_view(),name='job_list'),

] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
 
urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)