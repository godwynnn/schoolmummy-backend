from django.urls import path
from django.conf import settings
from django.conf.urls.static import static
from . import views as cviews


urlpatterns = [
    path('apply', cviews.Apply.as_view(), name='student_apply'),
    path('id-card', cviews.IdCard.as_view(), name='student_id_card'),
    path('profile', cviews.StudentProfile.as_view()),

    path('add-course', cviews.AddCourse.as_view(), name='student_add_course'),
    path('scores', cviews.MyScoreView.as_view(), name='student_scores'),
    # path('report/<str:class_id>/<str:term_id>', cviews.Report.as_view(), name='student_report'),
    path('report/<str:class_id>/<str:term_id>/download', cviews.DownloadReport.as_view(), name='student_download_report'),
    path('reports', cviews.SchoolReports.as_view(), name='student_reports'),
    path('courses', cviews.FindCourse.as_view(), name='student_courses'),
    path('classrooms', cviews.StudentClassrooms.as_view(), name='student_my_classrooms'),
    path('category-courses', cviews.CategoryCourses.as_view(), name='student_category_courses'),
    path('course', cviews.CourseDetails.as_view(), name='student_course_details'),
    path('my-courses', cviews.MyCourses.as_view(), name='student_my_courses'),
    path('application', cviews.StudentApplication.as_view(), name='student_application'),
    path('school/assignments', cviews.AssignmentsAPIView.as_view(),),
    path('school/assignment', cviews.AssignmentAPIView.as_view(),),
    path('school/assignment/submit', cviews.SubmitAssignmentAPIView.as_view(),),
    path('school/lessons', cviews.SchoolLessonListAPIView.as_view()),
    path('classroom/lessons', cviews.ClassroomLessonListAPIView.as_view()),
    path("school/mark-module-completed", cviews.MarkModuleCompletedView.as_view()),

    path('classroom/assignments', cviews.AssignmentsAPIView.as_view(),),
    path('classroom/assignment', cviews.AssignmentAPIView.as_view(),),
    path('classroom/assignment/submit', cviews.SubmitAssignmentAPIView.as_view(),),
    path('', cviews.StudentDashboard.as_view(), name='student_dashboard'),
    path('school-profiles', cviews.SchoolView.as_view()),
    path('school-invite', cviews.StudentInviteView.as_view()),
    path('attach-report-to-pin', cviews.AttachReportToPin.as_view(), name='student_attach_pin'),

] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
 
urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)