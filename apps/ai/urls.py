from django.urls import path
from .views import *



urlpatterns=[
    path("room-name", IndexView.as_view(), name="ai_index"),
    path("chats", ChatsView.as_view(), name="chats"),
    path("room-chats/<str:id>", RoomChatsView.as_view(), name="room-chats"),
    path("summarize", AIPerformanceReportView.as_view(),),
    path("school-summarize-reports", AISchoolReportOverview.as_view(),),
    path("gen-ai", GenerateWithAI.as_view(), name="gen_ai"),
    path("assist", AiAssistanceView.as_view(), name="ai_assist"),
    path("interests",UserInterestsView.as_view()),
    path("discoveries",DiscoveriesView.as_view()),
    path("discovery",DiscoveryView.as_view()),
    
]