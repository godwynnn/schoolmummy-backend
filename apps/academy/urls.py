# academy/urls.py

from .views import (
    AcademicCycleView, AllSessionsView, AssignStudentToCampus, CampusesView, ClassProfileView, ClassView, ClassesView, CreateSubjectView, DepartmentView, FacultyView, InviteStudentView, RemoveClassFromSchoolView, 
    RemoveSubjectFromSchoolView, SchoolAttendancesView, SchoolSlugCheckView, SchoolTestTypeView, SectionsView, AllSessionsView, CampusesView, ClassProfileView, ClassesView, CreateSubjectView, RemoveClassFromSchoolView, RemoveSubjectFromSchoolView, SectionsView, 
    SessionView, SubjectsView, JoinRequestView, StudentView, RemoveTeacherFromSchool,
    AssignTeacherToSchool, AssignTeacherToCampus, MakeAdminCampus, AssignTeacherToClass,
    AssignSubjectToTeacher, SuggestSchoolSlugView, TeacherCampusProfileView, TeacherInviteView, TeacherProfessional, StudentReportsView, SchoolCampusTeachersView,
    TeacherSchoolCampusProfileView, TeacherClassProfileView, ReportPinView,
    DashboardView, InviteTeacherView, SchoolCampusProfileView, AllSchoolsView, SchoolsView, TeacherSchoolProfilesView,
    TermsView, StudentProfileView, SchoolProfilesView, FeedbackView,
    StudentReportsView, StudentReportEditView,
    RolloverView,
    ManualPromotionView, PromotionHistoryView,
    GenerateReportView, GenerateReportsForTermView, RankingsView,OrganizationView, TestTypesView, UpdateSchoolSlugView
)
from django.conf import settings
from django.conf.urls.static import static
from django.urls import path

from django.conf import settings
from django.conf.urls.static import static


urlpatterns = [
    path('classes',ClassesView.as_view(), name="classes"),
    path('class',ClassView.as_view(), name="classes"),
    path('faculty',FacultyView.as_view(),),
    path('department',DepartmentView.as_view(),),
    path('sections',SectionsView.as_view(), name="sections"),
    path('subjects',SubjectsView.as_view()),
    path('test-types',TestTypesView.as_view()),
    path('all-sessions',AllSessionsView.as_view()),
    path('create-subject',CreateSubjectView.as_view()),
    path('school-test-types',SchoolTestTypeView.as_view()),
    path('session',SessionView.as_view()),
    path('cycle',AcademicCycleView.as_view()),
    path('join-request',JoinRequestView.as_view(), name="join-request"),
    # path('teacher-profiles',TeacherProfilesView.as_view(), name="teacher-profiles"),
    path('students',StudentView.as_view(), name="students"),
    path('remove-teacher',RemoveTeacherFromSchool.as_view(), name="remove-teacher"),
    path('remove-school-class',RemoveClassFromSchoolView.as_view()),
    path('remove-school-subject',RemoveSubjectFromSchoolView.as_view()),
    # path('remove-school-session',RemoveSessionFromSchoolView.as_view()),
    path('assign-school',AssignTeacherToSchool.as_view(), name="assign-teacher-school"),
    path('assign-subject',AssignSubjectToTeacher.as_view()),
    path('assign-campus',AssignTeacherToCampus.as_view(), name="assign-teacher-campus"),
    path('student/assign-campus',AssignStudentToCampus.as_view(), name="assign-teacher-campus"),
    path('make-campus-admin',MakeAdminCampus.as_view(), name="make-admin-campus"),
    path('assign-class',AssignTeacherToClass.as_view(), name="assign-teacher-class"),
    path('teacher-professional',TeacherProfessional.as_view(), name="teacher-professional"),
    path('student/reports',StudentReportsView.as_view(), name="student-reports"),
    path('student/report/edit',StudentReportEditView.as_view(), name="student-report-edit"),
    path('school-campus-teachers',SchoolCampusTeachersView.as_view(), name="school-campus-teachers"),
    path('teacher-school-campus-profile',TeacherSchoolCampusProfileView.as_view(), name="teacher-school-campus-profile"),
    path('teacher-class-profiles',TeacherClassProfileView.as_view(), name="teacher-class-profile"),
    path('campuses',CampusesView.as_view(), name="admin-campuses"),
    path('report-pins',ReportPinView.as_view(), name="report-pins"),
    path('dashboard',DashboardView.as_view(), name="dashboard"),
    path('invite-teacher',InviteTeacherView.as_view()),
    path('invite-student',InviteStudentView.as_view()),
    path('school-campus-profile',SchoolCampusProfileView.as_view(), name="school-campus-profile"),
    path('all-schools',AllSchoolsView.as_view(), name="all-schools"),
    path('schools',SchoolsView.as_view(), name="schools"),
    path('terms',TermsView.as_view(), name="terms"),
    path('student-profile',StudentProfileView.as_view(), name="student-profile"),
    path('class-profile',ClassProfileView.as_view(),),
    path('campus-profile',TeacherCampusProfileView.as_view(),),
    path('feedback',FeedbackView.as_view(), name="feedback"),
    path('school-profiles',SchoolProfilesView.as_view(), name="school-profiles"),
    path('teacher-school-profile',TeacherSchoolProfilesView.as_view(), name="teacher-school-profiles"),
    path('rollover',RolloverView.as_view(), name="rollover"),
    path('promotions/manual',ManualPromotionView.as_view(), name="manual-promotion"),
    path('promotions/history',PromotionHistoryView.as_view(), name="promotion-history"),
    path('reports/generate',GenerateReportView.as_view(), name="report-generate"),
    path('reports/generate-term',GenerateReportsForTermView.as_view(), name="report-generate-term"),
    path('rankings',RankingsView.as_view()),
    path('suggest-slug',SuggestSchoolSlugView.as_view()),
    path('school/update/slug',UpdateSchoolSlugView.as_view()),
    path('school/check/slug',SchoolSlugCheckView.as_view()),
    path(
        "invite",
        TeacherInviteView.as_view(),
        name="",
    ),
    path('organization',OrganizationView.as_view()),
    path('school-attendances',SchoolAttendancesView.as_view()),
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
 
urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)