from django.urls import path
from .views import *



urlpatterns=[
    path("create-child", ParentCreateChildView.as_view(), name="create_child"),
    path("request-admission", RequestChildAdmissionView.as_view(), name="request_admission"),
    path("approve-admission/<str:id>", ApproveAdmissionRequest.as_view(), name="approve_admission"),
    path("children", ParentChildrenView.as_view(), name="children"),

]