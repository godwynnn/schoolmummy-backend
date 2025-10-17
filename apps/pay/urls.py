from django.urls import path
from . import views as payviews

urlpatterns = [
    # path('make-payment', payviews.MakePayment.as_view(),name='pay'),
    path('withdraw', payviews.Withdraw.as_view(),name='withdraw'),
    path('', payviews.Dashboard.as_view(),name='pay_dashboard'),
    path('my-transactions', payviews.MyTransactions.as_view(),name='my_transactions'),
    path('my-payments', payviews.MyPayments.as_view(),name='my_payments'),
    path('check-account-number', payviews.CheckAccountNumber.as_view(),name='check_account_number'),
    path("payments", payviews.Payment.as_view(),name='make_payment'),
    path("webhook/paystack", payviews.PaystackWebhookView.as_view()),
    # path("webhook/stripe", payviews.stripe_webhook),
    # path("webhook/paypal", payviews.paypal_webhook),
    path("subscribe", payviews.Subscribe.as_view(),name='subscribe'),
    path('confirm', payviews.ConfirmPayment.as_view(),name='confirm_payment'),
    path('cancel-payment/<str:pay_id>', payviews.CancelPayment.as_view(),name='cancel_payment'),
    path('initiate', payviews.InitiatePaymentView.as_view(),name='initiate_payment'),
    path('initiate/<str:id>', payviews.MakePaymentView.as_view(),name='proceed_payment'),
    path('webhook/stripe', payviews.StripeWebhook,name='stripe_webhook'),

#   path("stripe-init/", payviews.initialize_stripe_payment, name="stripe-init"),
    # path("paypal-init/", payviews.initialize_paypal_payment, name="paypal-create"),
    # path("paystack-init/", payviews.initialize_paystack_payment),
    # path("capture-paypal-order/", payviews.CapturePayPalOrder.as_view(), name="paypal-capture"),
]
