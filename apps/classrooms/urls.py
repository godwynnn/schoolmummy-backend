from django.contrib import admin
from django.urls import path, include, re_path
from django.contrib import admin
from django.conf import settings
from django.conf.urls.static import static
from django.shortcuts import render, get_object_or_404
from django.views.static import serve
from . import views as cviews


urlpatterns = [

    path('classroom-messages', cviews.ClassMessgages.as_view()),
    path('classrooms', cviews.ClassroomsView.as_view()),
    path('join', cviews.JoinClassroomView.as_view()),
    path('add-class', cviews.AddClasView.as_view()),
    path('invite', cviews.InviteParticipantView.as_view()),
    path('remove-participant', cviews.RemoveParticipantView.as_view()),
    path('classroom', cviews.ClassroomView.as_view()),
    path('classroom-modules', cviews.ClassroomModules.as_view(),
         name='classroom_modules'),

    # path('classroom-assigments', cviews.ClassroomAssignmentsView.as_view(),
    #      name='classroom_assignments'),
  path("assignments", cviews.AssignmentListCreateAPIView.as_view(), name="assignment-list-create"),
#   path("student/assignments", cviews.AssignmentListCreateAPIView.as_view(), name="assignment-list-create"),
    path("assignment", cviews.AssignmentDetailAPIView.as_view(), name="assignment-detail"),

    # Submissions
    path("assignments/<int:pk>/submissions/my/", cviews.MySubmissionsAPIView.as_view(), name="my-submissions"),
    path("assignments/<int:pk>/submit", cviews.SubmitAssignmentAPIView.as_view(), name="submit-assignment"),
    path("assignments/<int:pk>/submissions/", cviews.AllSubmissionsAPIView.as_view(), name="all-submissions"),

    # Grading a submission
    path(
        "assignments/<int:assignment_pk>/submissions/<int:submission_pk>/grade",
        cviews.GradeSubmissionAPIView.as_view(),
        name="grade-submission",
    ),
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
