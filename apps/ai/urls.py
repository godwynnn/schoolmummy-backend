from django.urls import path
from .views import *



urlpatterns=[
    path("room-name", IndexView.as_view(), name="ai_index"),
    path("chats", ChatsView.as_view(), name="chats"),
    path("room-chats/<str:id>", RoomChatsView.as_view(), name="room-chats"),
    path("report", AIPerformanceReportView.as_view(), name="report"),
    
]