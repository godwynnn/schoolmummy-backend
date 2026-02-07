from django.urls import path
from .views import *



urlpatterns=[
    
    path("tests", TestData.as_view(), name="test_data"),
    path("student/school/tests", SchoolTest.as_view(), name="test_data"),
    path("test/questions", TestQuestions.as_view()),
    path("test/submissions", TestSubmissions.as_view()),
    path("classroom/tests/<str:id>", GetStudentClassroomTestView.as_view(), name="classroom_tests"),
    path("question/ai/<str:id>", CreateQuestionsByAiView.as_view(), name="create_questions_ai"),
    path("question/<str:id>", CreateQuestionView.as_view(), name="create_questions"),
    path("test/<str:id>/check", CheckTestView.as_view(), name="check_test"),
    path("test/<str:id>/start", TakeTestView.as_view(), name="take_test"),
    path("apply/<str:id>", ApplyForTestView.as_view(), name="apply_test"),
    path("test/submission", GetSubmissionDataView.as_view(), name="test_submit"),
    path("test/submission/<str:id>", GetSubmissionDataDetailView.as_view(), name="test_submit_detail"),
    path("topics", GetTopicsView.as_view(), name="cbt_topics"),
    path("question/edit/<str:id>", EditQuestionView.as_view(), name="edit_question"),
    path("mock-test",MockTestView.as_view(), name="mock_test"),
    path("mock-test/<str:id>",MockTestsDetailView.as_view(), name="mock_test_detail"),
    path('school/class/tests', SchoolClassTestsView.as_view()),
    path('organization/competition', OrganizationTestView.as_view()),
    path('classroom/tests', ClassroomTestsView.as_view()),
    path('revision', RevisionView.as_view()),
    path('revision/<str:id>', RevisionDetailView.as_view()),

]