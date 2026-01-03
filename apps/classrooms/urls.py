from django.urls import path
from django.conf import settings
from django.conf.urls.static import static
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
  path("school/assignments", cviews.AssignmentListCreateAPIView.as_view(), name="assignment-list-create"),
  path("assignments", cviews.ClassroomAssignmentListCreateAPIView.as_view(), name="assignment-list-create"),
  path("lessons", cviews.LessonListCreateAPIView.as_view()),
  path("topics", cviews.TopicListCreateAPIView.as_view()),
  path("modules", cviews.ModuleListCreateAPIView.as_view()),
  path("media", cviews.GenericMediaView.as_view()),
#   path("student/assignments", cviews.AssignmentListCreateAPIView.as_view(),),
    path("assignment", cviews.AssignmentDetailAPIView.as_view(), name="assignment-detail"),

    # Submissions
    path("assignments/<int:pk>/submissions/my/", cviews.MySubmissionsAPIView.as_view(), name="my-submissions"),
    path("assignments/<int:pk>/submit", cviews.SubmitAssignmentAPIView.as_view(), name="submit-assignment"),
    path("assignments/<int:pk>/submissions/", cviews.AllSubmissionsAPIView.as_view(), name="all-submissions"),

    # Grading a submission
    path(
        "grade-submission",
        cviews.GradeSubmissionAPIView.as_view(),
        name="grade-submission",
    ),
    path("profile", cviews.StudentClassroomProfileView.as_view()),
    path("mark-module-completed", cviews.MarkModuleCompletedView.as_view()),
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
