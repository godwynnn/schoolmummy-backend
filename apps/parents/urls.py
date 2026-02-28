from django.urls import path
from .views import *



urlpatterns=[
    path("create-child", ParentCreateChildView.as_view(), name="create_child"),
    path("admissions/<str:id>", AllAdmissionRequest.as_view(), name="admissions"),
    path("request-admission", RequestChildAdmissionView.as_view(), name="request_admission"),
    path("approve-admission/<str:id>", ApproveAdmissionRequest.as_view(), name="approve_admission"),
     path("reject-admission/<str:id>", RejectAdmissionRequest.as_view(), name="reject_admission"),
    path("children", ParentChildrenView.as_view(), name="children"),
    path("child/<str:id>", ParentChildDetailView.as_view(), name="child"),
    path("request-child/access", RequestChildAccessView.as_view(), name="request_child_access"),
    path("all/request/access/<str:id>", AllParentChildAccessRequests.as_view()),
    path("request/access/approve/<str:id>", ApproveParentRequestView.as_view()),
    path("request/access/reject/<str:id>", RejectParentRequestView.as_view()),
    path("contracts", ParentsContractsView.as_view()),
    path("contract/<str:id>", ParentContractDetailView.as_view()),

]