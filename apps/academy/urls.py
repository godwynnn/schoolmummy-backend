# academy/urls.py
from django.urls import path
from .views import (
    CampusesView, ClassesView, SectionsView, SubjectsView, ScoresView, JoinRequestView, StudentView, RemoveStudentFromSchool, RemoveTeacherFromSchool,
    AssignTeacherToSchool, AssignTeacherToCampus, MakeAdminCampus, AssignTeacherToClass,
    AssignSubjectToTeacher, TeacherInviteView, TeacherProfessional, StudentReportsView, SchoolCampusTeachersView,
    TeacherSchoolCampusProfileView, TeacherClassProfileView, ReportPinView,
    DashboardView, InviteTeacherView, SchoolCampusProfileView, AllSchoolsView, SchoolsView, TeacherSchoolProfilesView,
    TermsView, SessionsView, StudentProfileView, SchoolProfilesView, FeedbackView,
    StudentReportsView, StudentReportEditView,
    SessionsView, RolloverView,
    ManualPromotionView, PromotionHistoryView,
    GenerateReportView, GenerateReportsForTermView, RankingsView,CreateOrganizationView
)
from django.urls import path
from django.conf import settings
from django.conf.urls.static import static


urlpatterns = [
    path('classes',ClassesView.as_view(), name="classes"),
    path('sections',SectionsView.as_view(), name="sections"),
    path('subjects',SubjectsView.as_view(), name="subjects"),
    path('scores',ScoresView.as_view(), name="scores"),
    path('join-request',JoinRequestView.as_view(), name="join-request"),
    # path('teacher-profiles',TeacherProfilesView.as_view(), name="teacher-profiles"),
    path('students',StudentView.as_view(), name="students"),
    path('remove-student',RemoveStudentFromSchool.as_view(), name="remove-student"),
    path('remove-teacher',RemoveTeacherFromSchool.as_view(), name="remove-teacher"),
    path('assign-teacher-school',AssignTeacherToSchool.as_view(), name="assign-teacher-school"),
    path('assign-teacher-campus',AssignTeacherToCampus.as_view(), name="assign-teacher-campus"),
    path('make-admin-campus',MakeAdminCampus.as_view(), name="make-admin-campus"),
    path('assign-teacher-class',AssignTeacherToClass.as_view(), name="assign-teacher-class"),
    path('assign-subject-teacher',AssignSubjectToTeacher.as_view(), name="assign-subject-teacher"),
    path('teacher-professional',TeacherProfessional.as_view(), name="teacher-professional"),
    path('student-reports',StudentReportsView.as_view(), name="student-reports"),
    path('student-report-edit',StudentReportEditView.as_view(), name="student-report-edit"),
    path('school-campus-teachers',SchoolCampusTeachersView.as_view(), name="school-campus-teachers"),
    path('teacher-school-campus-profile',TeacherSchoolCampusProfileView.as_view(), name="teacher-school-campus-profile"),
    path('teacher-class-profile',TeacherClassProfileView.as_view(), name="teacher-class-profile"),
    path('campuses',CampusesView.as_view(), name="admin-campuses"),
    path('report-pins',ReportPinView.as_view(), name="report-pins"),
    path('dashboard',DashboardView.as_view(), name="dashboard"),
    path('invite-teacher',InviteTeacherView.as_view(), name="invite-teacher"),
    path('school-campus-profile',SchoolCampusProfileView.as_view(), name="school-campus-profile"),
    path('all-schools',AllSchoolsView.as_view(), name="all-schools"),
    path('schools',SchoolsView.as_view(), name="schools"),
    path('terms',TermsView.as_view(), name="terms"),
    path('session',SessionsView.as_view(), name="session"),
    path('student-profile',StudentProfileView.as_view(), name="student-profile"),
    path('feedback',FeedbackView.as_view(), name="feedback"),
    path('school-profiles',SchoolProfilesView.as_view(), name="school-profiles"),
    path('teacher-school-profile',TeacherSchoolProfilesView.as_view(), name="teacher-school-profiles"),
    path('rollover',RolloverView.as_view(), name="rollover"),
    path('promotions/manual',ManualPromotionView.as_view(), name="manual-promotion"),
    path('promotions/history',PromotionHistoryView.as_view(), name="promotion-history"),
    path('reports/generate',GenerateReportView.as_view(), name="report-generate"),
    path('reports/generate-term',GenerateReportsForTermView.as_view(), name="report-generate-term"),
    path('rankings',RankingsView.as_view(), name="rankings"),
    path(
        "invite",
        TeacherInviteView.as_view(),
        name="",
    ),
    path('organization/create',CreateOrganizationView.as_view(), name="create_organization"),
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
 
urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)