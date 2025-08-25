from django.contrib import admin
from django.urls import path, include, re_path
from django.contrib import admin
from django.conf import settings
from django.conf.urls.static import static
from django.shortcuts import render, get_object_or_404
from django.views.static import serve
from . import views as cviews


urlpatterns = [
    path("", cviews.Dashboard.as_view(), name="instructor_dashboard"),
    path("dashboard", cviews.Dashboard.as_view(), name="instructor_dashboard"),
    path("students", cviews.StudentView.as_view(), name="instructor_students"),
    path('remove-student',cviews.RemoveStudentFromSchool.as_view()),
    path('campus-profile',cviews.TeacherSchoolCampusProfile.as_view()),
    path('class-profile',cviews.TeacherClassProfileView.as_view()),

    path("classes", cviews.Classes.as_view(), name="instructor_classes"),
    path(
        "class/<str:class_id>", cviews.ClassView.as_view(), name="instructor_class_view"
    ),
    path(
        "class/<str:class_id>/students",
        cviews.ClassStudentsView.as_view(),
        name="instructor_class_students_view",
    ),
    path(
        "teach-a-course",
        cviews.TeachACourse.as_view(),
        name="instructor_teach_a_course",
    ),
    path(
        "e-classrooms",
        cviews.InstructorClassrooms.as_view(),
        name="instructor_classrooms",
    ),
    path(
        "scores/<int:class_id>",
        cviews.ClassScoreView.as_view(),
        name="instructor_scores",
    ),
    path(
        "scores/contents/<int:class_id>",
        cviews.ClassScoreContentsView.as_view(),
        name="instructor_score_contents",
    ),
    path(
        "scores/<int:class_id>/<int:subject_id>",
        cviews.ClassSubjectScoreView.as_view(),
        name="instructor_subject_scores",
    ),
    path(
        "scores",
        cviews.Scores.as_view(),
        name="instructor_add_score",
    ),
    path(
        "edit-score/<int:score_id>",
        cviews.EditScore.as_view(),
        name="instructor_edit_score",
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
        "profiles",
        cviews.TeacherProfilesView.as_view(),
        name="instructor_profiles",
    ),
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
    path('assign-class',cviews.AssignTeacherToClass.as_view(),name='admin_teacher_assign_class'),
    path('assign-subject',cviews.AssignSubjectToTeacher.as_view(),name='admin_teacher_assign_subject'),
    path('remove',cviews.RemoveTeacherFromSchool.as_view(),name='admin_teacher_remove'),
    path('professional',cviews.TeacherProfessional.as_view(),name='teacher_professional'),
    path('student/reports',cviews.StudentReports.as_view(),),
    path('campus-teachers',cviews.SchoolCampusTeachers.as_view(),),

] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
