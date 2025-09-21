from django.contrib import admin
from django.urls import path, include, re_path
from django.contrib import admin
from django.conf import settings
from django.conf.urls.static import static
from django.shortcuts import render, get_object_or_404
from django.views.static import serve
from .views import *


urlpatterns = [
  path("", Dashboard.as_view(), name="instructor_dashboard"),
    path("dashboard", Dashboard.as_view(), name="instructor_dashboard"),
    path("students", StudentView.as_view(), name="instructor_students"),
    path('remove-student',RemoveStudentFromSchool.as_view()),
    path('campus-profile',TeacherSchoolCampusProfile.as_view()),
    path('class-profile',TeacherClassProfileView.as_view()),

    # path("classes", Classes.as_view(), name="instructor_classes"),
    # path(
    #     "class/<str:class_id>", ClassView.as_view(), name="instructor_class_view"
    # ),
    # path(
    #     "class/<str:class_id>/students",
    #     ClassStudentsView.as_view(),
    #     name="instructor_class_students_view",
    # ),
    # path(
    #     "teach-a-course",
    #     TeachACourse.as_view(),
    #     name="instructor_teach_a_course",
    # ),
    # path(
    #     "e-classrooms",
    #     InstructorClassrooms.as_view(),
    #     name="instructor_classrooms",
    # ),
    # path(
    #     "scores/<int:class_id>",
    #     ClassScoreView.as_view(),
    #     name="instructor_scores",
    # ),
    # path(
    #     "scores/contents/<int:class_id>",
    #     ClassScoreContentsView.as_view(),
    #     name="instructor_score_contents",
    # ),
    # path(
    #     "scores/<int:class_id>/<int:subject_id>",
    #     ClassSubjectScoreView.as_view(),
    #     name="instructor_subject_scores",
    # ),
    path(
        "scores",
        Scores.as_view(),
        name="instructor_add_score",
    ),
    path(
        "edit-score/<int:score_id>",
        EditScore.as_view(),
        name="instructor_edit_score",
    ),
    path(
        "score-template/download/<int:class_id>/<int:subject_id>",
        DownloadScoresTemplate.as_view(),
        name="instructor_download_score_template",
    ),
    path(
        "upload-score-template/<int:class_id>/<int:subject_id>",
        UploadScores.as_view(),
        name="instructor_upload_score_template",
    ),
    path(
        "join/request",
        JoinRequestView.as_view(),
        name="instructor_join_request",
    ),
    path(
        "profiles",
        TeacherProfilesView.as_view(),
        name="instructor_profiles",
    ),
    path(
        "invite",
        TeacherInviteView.as_view(),
        name="",
    ),
      path(
        "teacher-profile",
        TeacherView.as_view(),
        name="teacher_teacher_profile",
    ),
    path(
        "report",
        StudentReport.as_view(),
        name="instructor_report",
    ),
    path(
        "invite-teacher",
        InviteTeacherView.as_view(),
        name="instructor_invite_teacher",
    ),
    path('assign-class',AssignTeacherToClass.as_view(),name='admin_teacher_assign_class'),
    path('assign-subject',AssignSubjectToTeacher.as_view(),name='admin_teacher_assign_subject'),
    path('remove',RemoveTeacherFromSchool.as_view(),name='admin_teacher_remove'),
    path('professional',TeacherProfessional.as_view(),name='teacher_professional'),
    path('student/reports',StudentReports.as_view(),),
    path('campus-teachers',SchoolCampusTeachers.as_view(),),
    path('classes', ClassesView.as_view(), name='academy_classes'),
    path('sections', SectionsView.as_view(), name='academy_sections'),
    path('school-profiles', SchoolProfilesView.as_view(), name='academy_schools'),
    path('subjects', SubjectsView.as_view(), name='academy_subjects'),
    path('terms', TermsView.as_view(), name='academy_terms'),
    path('schools', SchoolsView.as_view(), name='admin_school'),
    path('feedback', FeedbackView.as_view(),),
    path('campuses', CampusesView.as_view(),),
    path('teacher', TeacherView.as_view(),),
    path('students', StudentView.as_view(), name='admin_students'),
    # path('plan', PlanView.as_view(), name='admin_plan'),
    # path('campuses', AdminCampuses.as_view(), name='admin_campuses'),
    path('campuses/<str:id>', AdminCampusDetails.as_view(), name='admin_campus_detail'),
    path('campuses/classes/<str:campus_id>', AdminClasses.as_view(), name='admin_classes'),
    path('campuses/class/<str:class_id>', AdminClassDetails.as_view(), name='admin_class_details'),
    path('campuses/class-content/<str:class_id>', AdminClassContentsView.as_view(), name='admin_class_contents'),
    path('campuses/student/<str:student_id>', AdminStudentProfile.as_view(), name='admin_student_profile'),
    path('join-request',JoinRequestView.as_view(),name='admin_join_request'),
    path('teacher/assign-school',AssignTeacherToSchool.as_view(),name='admin_teacher_assign_school'),
    path('teacher/assign-campus',AssignTeacherToCampus.as_view(),name='admin_teacher_assign_campus'),
    path('teacher/assign-class',AssignTeacherToClass.as_view(),name='admin_teacher_assign_class'),
    path('teacher/assign-subject',AssignSubjectToTeacher.as_view(),name='admin_teacher_assign_subject'),
    path('teacher/remove',RemoveTeacherFromSchool.as_view(),name='admin_teacher_remove'),
    path('remove-student',RemoveStudentFromSchool.as_view()),
    path('make-campus-admin',MakeAdminCampus.as_view(),name='admin_make_campus_admin'),
    path('pins',ReportPinView.as_view(),name='admin_report_pins'),
    path('teacher/invite',InviteTeacherView.as_view(),name='admin_invite_teacher'),
    path('student/reports',StudentReports.as_view(),),
    path('campus-profile',SchoolCampusProfile.as_view(),),
    path('student-profile', StudentProfileView.as_view(), name='academy_student_profile'),
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
 
urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)