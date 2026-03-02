from django.urls import path
from django.conf import settings
from django.conf.urls.static import static
from . import views as cviews


urlpatterns = [
    path("", cviews.Dashboard.as_view(), name="instructor_dashboard"),
    path("dashboard", cviews.Dashboard.as_view(), name="instructor_dashboard"),
    path("students", cviews.StudentView.as_view(), name="instructor_students"),
    path('remove-student', cviews.RemoveStudentFromSchool.as_view()),
    path('campus-profile', cviews.TeacherSchoolCampusProfile.as_view()),
    path('class-profile', cviews.TeacherClassProfileView.as_view()),
    path(
        "teach-a-course",
        cviews.TeachACourse.as_view(),
        name="instructor_teach_a_course",
    ),
    path(
        "scores",
        cviews.Scores.as_view(),
        name="instructor_add_score",
    ),
    path(
        "score-template/download/<int:class_id>/<int:subject_id>",
        cviews.DownloadScoresTemplate.as_view(),
        name="instructor_download_score_template",
    ),
    path(
        "upload-score-template/<int:class_id>/<int:subject_id>",
        cviews.UploadScores.as_view(),
        name="instructor_upload_score_template",
    ),
    path(
        "join/request",
        cviews.JoinRequestView.as_view(),
        name="instructor_join_request",
    ),
    path(
        "school-profiles",
        cviews.TeacherProfilesView.as_view(),
    ),
    path(
        "class-profiles",
        cviews.TeacherClassProfilesView.as_view(),
    ),
    path('school-messages', cviews.ClassMessagesView.as_view()),
    path('school/class/students', cviews.ClassStudentsView.as_view()),
    path('school/class/student', cviews.ClassStudentView.as_view()),
    path('school/class/student/promote-demote', cviews.StudentPromotionView.as_view()),
    path('school/class/student/accept', cviews.StudentAcceptanceView.as_view()),
    path('school/class/student/reports', cviews.StudentReportsView.as_view()),
    path('school/class/teachers', cviews.ClassTeachersView.as_view()),
    path("assignments", cviews.AssignmentListCreateAPIView.as_view()),
    path("school/class/attendances", cviews.ClassAttendancesView.as_view()),

    #   path("student/assignments", cviews.AssignmentListCreateAPIView.as_view(),),
    path("assignment", cviews.AssignmentDetailAPIView.as_view(),
         name="assignment-detail"),
    path(
        "grade-submission",
        cviews.GradeSubmissionAPIView.as_view(),
        name="grade-submission",
    ),
    # Submissions
    path("assignments/<int:pk>/submissions/my/",
         cviews.MySubmissionsAPIView.as_view(), name="my-submissions"),
    path("assignments/<int:pk>/submit",
         cviews.SubmitAssignmentAPIView.as_view(), name="submit-assignment"),
    path("assignments/<int:pk>/submissions/",
         cviews.AllSubmissionsAPIView.as_view(), name="all-submissions"),
    path(
        "invite",
        cviews.TeacherInviteView.as_view(),
        name="",
    ),
    path(
        "teacher-profile",
        cviews.TeacherView.as_view(),
        name="teacher_teacher_profile",
    ),
    path(
        "report",
        cviews.StudentReport.as_view(),
        name="instructor_report",
    ),
    path(
        "invite-teacher",
        cviews.InviteTeacherView.as_view(),
        name="instructor_invite_teacher",
    ),
    path('assign-class', cviews.AssignTeacherToClass.as_view(),
         name='admin_teacher_assign_class'),
    path('assign-subject', cviews.AssignSubjectToTeacher.as_view(),
         name='admin_teacher_assign_subject'),
    path('remove', cviews.RemoveTeacherFromSchool.as_view(),
         name='admin_teacher_remove'),
    path('professional', cviews.TeacherProfessional.as_view(),
         name='teacher_professional'),
    path('school/student/reports', cviews.StudentReports.as_view(),),
    path('campus-teachers', cviews.SchoolCampusTeachers.as_view(),),
    path('school/scores', cviews.ScoresView.as_view()),
    path('school/scores/update-publish-status',
         cviews.UpdateScorePublishStatusView.as_view()),
    path('school/lessons', cviews.LessonListCreateAPIView.as_view()),
    path('classroom/lessons', cviews.ClassroomLessonListAPIView.as_view()),
    path('school/topics', cviews.TopicListCreateAPIView.as_view()),
  path("school/modules", cviews.ModuleListCreateAPIView.as_view()),
    path(
        "school/invite",
        cviews.TeacherInviteView.as_view(),
        name="",
    ),
    path(
        "service",
        cviews.TeacherServiceView.as_view(),
        name="",
    ),
    # path(
    #     "teacher/service/request",
    #     cviews.RequestTeacherService.as_view(),
    #     name="",
    # ),
    path(
        "service/status/<str:id>",
        cviews.TeacherServiceRequestStatus.as_view(),
        name="",
    ),

    path(
        "find",
        cviews.TutorsView.as_view(),
        name="",
    ),
    path(
        "find/<str:id>",
        cviews.TutorDetailView.as_view(),
        name="",
    ),

    path(
        "pay/request/<str:id>",
        cviews.TutorPaymentRequest.as_view(),
        name="",
    ),

    path(
        "pay/request/approve/<str:id>",
        cviews.ApproveTutorPaymentRequest.as_view(),
        name="",
    ),

    path(
        "pay/request/reject/<str:id>",
        cviews.RejectTutorPaymentRequest.as_view(),
        name="",
    ),
    path(
        "invoice/<str:id>",
        cviews.TeacherInvoiceView.as_view(),
        name="",
    ),

    path(
        "earnings",
        cviews.EarningsView.as_view(),
        name="",
    ),




] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
