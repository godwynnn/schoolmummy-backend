from django.contrib import admin
from django.urls import path, include, re_path
from django.contrib import admin
from django.conf import settings
from django.conf.urls.static import static
from django.shortcuts import render, get_object_or_404
from django.views.static import serve
from . import views as cviews


urlpatterns = [
    path('apply', cviews.Apply.as_view(), name='student_apply'),
    path('id-card', cviews.IdCard.as_view(), name='student_id_card'),

    path('add-course', cviews.AddCourse.as_view(), name='student_add_course'),
    path('scores', cviews.MyScoreView.as_view(), name='student_scores'),
    # path('result/<str:class_id>/<str:term_id>', cviews.Result.as_view(), name='student_result'),
    path('result/<str:class_id>/<str:term_id>/download', cviews.DownloadResult.as_view(), name='student_download_result'),
    path('results', cviews.Results.as_view(), name='student_results'),
    path('courses', cviews.FindCourse.as_view(), name='student_courses'),
    path('classrooms', cviews.StudentClassrooms.as_view(), name='student_my_classrooms'),
    path('category-courses', cviews.CategoryCourses.as_view(), name='student_category_courses'),
    path('course', cviews.CourseDetails.as_view(), name='student_course_details'),
    path('my-courses', cviews.MyCourses.as_view(), name='student_my_courses'),
    path('application', cviews.StudentApplication.as_view(), name='student_application'),
    path('courses-categories-list', cviews.CoursesAndCategories.as_view(), name='courses_categories_list'),
    path('', cviews.StudentDashboard.as_view(), name='student_dashboard'),
    path('schools', cviews.SchoolView.as_view(), name='student_schools'),
    path('attach-result-to-pin', cviews.AttachResultToPin.as_view(), name='student_attach_pin'),

] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
 
urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)