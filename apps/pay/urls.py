from django.contrib import admin
from django.urls import path
from django.urls import include, re_path
from . import views as payviews
from rest_framework.routers import DefaultRouter

urlpatterns = [
    # path('make-payment', payviews.MakePayment.as_view(),name='pay'),
    path('withdraw', payviews.Withdraw.as_view(),name='withdraw'),
    path('', payviews.Dashboard.as_view(),name='pay_dashboard'),
    path('my-transactions', payviews.MyTransactions.as_view(),name='my_transactions'),
    path('my-payments', payviews.MyPayments.as_view(),name='my_payments'),
    path('check-account-number', payviews.CheckAccountNumber.as_view(),name='check_account_number'),
    path("payment", payviews.Payment.as_view(),name='make_payment'),
    path("subscribe", payviews.Subscribe.as_view(),name='subscribe'),
       path('confirm-payment', payviews.ConfirmPayment.as_view(),name='confirm_payment'),
       path('cancel-payment/<str:pay_id>', payviews.CancelPayment.as_view(),name='cancel_payment'),


]
