from django.urls import path
from django.conf import settings
from django.conf.urls.static import static
from . import views as partners_views

urlpatterns = [
    # Partner referral activation
    path('referrals/activate', partners_views.ActivateReferralView.as_view(), name='activate_referral'),

    # List of referrals for partner
    path('referrals', partners_views.PartnerReferralsView.as_view(), name='partner_referrals'),

    # List of commissions for partner
    path('commissions', partners_views.PartnerCommissionsView.as_view(), name='partner_commissions'),

    # List of payouts for partner
    path('payouts', partners_views.PartnerPayoutsView.as_view(), name='partner_payouts'),

    # Partner dashboard summary + chart data
    path('dashboard', partners_views.PartnerDashboardView.as_view(), name='partner_dashboard_data'),

    # Optional: register partner (commented)
    # path('partners/register', partners_views.RegisterPartner.as_view(), name='register_partner'),
]

# Serve media and static files in development
urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
