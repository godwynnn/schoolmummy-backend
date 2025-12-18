from django.contrib import admin
from django.urls import path, include, re_path
from django.contrib import admin
from django.conf import settings
from django.conf.urls.static import static
from django.shortcuts import render, get_object_or_404
from django.views.static import serve
from .views import *



urlpatterns=[
    
    path("tests", TestData.as_view(), name="test_data"),
    path("classroom/tests/<str:id>", GetStudentClassroomTestView.as_view(), name="classroom_tests"),
    path("question/ai/<str:id>", CreateQuestionsByAiView.as_view(), name="create_questions_ai"),
    path("question/<str:id>", CreateQuestionView.as_view(), name="create_questions"),
    path("test/<str:id>/check", CheckTestView.as_view(), name="check_test"),
    path("test/<str:id>", TakeTestView.as_view(), name="take_test"),
    path("apply/<str:id>", ApplyForTestView.as_view(), name="apply_test"),
    path("test/submission", GetSubmissionDataView.as_view(), name="test_submit"),
    path("test/submission/<str:id>", GetSubmissionDataDetailView.as_view(), name="test_submit_detail"),
    path("topics", GetTopicsView.as_view(), name="cbt_topics"),
    path("question/edit/<str:id>", EditQuestionView.as_view(), name="edit_question"),
    path("mock-test",MockTestView.as_view(), name="mock_test"),
    path("mock-test/<str:id>",MockTestsDetailView.as_view(), name="mock_test_detail"),
]