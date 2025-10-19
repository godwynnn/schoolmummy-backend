from django.urls import path

from apps.pay.confirm import FlutterwaveConfirmView, PayPalConfirmView, PaystackConfirmView, StripeConfirmView
from apps.pay.initialize import InitializeFlutterwavePayment, InitializePaypalPayment, InitializePaystackPayment, InitializeStripePayment
from apps.pay.webhooks import FlutterwaveWebhookView, PaypalWebhookView, PaystackWebhookView, StripeWebhookView
from . import views as payviews

urlpatterns = [
    # path('make-payment', payviews.MakePayment.as_view(),name='pay'),
    path('withdraw', payviews.Withdraw.as_view(), name='withdraw'),
    path('', payviews.Dashboard.as_view(), name='pay_dashboard'),
    path('my-transactions', payviews.MyTransactions.as_view(),
         name='my_transactions'),
    path('my-payments', payviews.MyPayments.as_view(), name='my_payments'),
    path('check-account-number', payviews.CheckAccountNumber.as_view(),
         name='check_account_number'),
    path("payments", payviews.PaymentView.as_view(), name='make_payment'),
    path("webhook/flutterwave", FlutterwaveWebhookView.as_view()),
    path("webhook/paystack", PaystackWebhookView.as_view()),
    path("webhook/stripe", StripeWebhookView.as_view()),
    path("webhook/paypal", PaypalWebhookView.as_view()),
    path("subscribe", payviews.Subscribe.as_view(), name='subscribe'),
    path('cancel-payment/<str:pay_id>',
         payviews.CancelPayment.as_view(), name='cancel_payment'),
    path("confirm/flutterwave", FlutterwaveConfirmView.as_view(),),
    path("confirm/stripe", StripeConfirmView.as_view(),),
    path("confirm/paypal", PayPalConfirmView.as_view(),),
    path("confirm/paystack", PaystackConfirmView.as_view()),
    path("init/stripe", InitializeStripePayment.as_view()),
    path("init/flutterwave", InitializeFlutterwavePayment.as_view()),
    path("init/paypal", InitializePaypalPayment.as_view(),),
    path("init/paystack", InitializePaystackPayment.as_view()),
    # path("capture-paypal-order/", payviews.CapturePayPalOrder.as_view(), name="paypal-capture"),
]
