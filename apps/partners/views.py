from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.shortcuts import get_object_or_404
from django.core.exceptions import ObjectDoesNotExist
from django.utils import timezone
from django.db.models import Sum
from apps.account.models import Plan
from apps.account.serializers import PlanSerializer
from .models import Partner, Referral, Commission
from datetime import timedelta
from apps.authentication.models import User

class ActivateReferralView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        """
        Partner activates a referral using the referral's public_id
        """
        data = request.data
        public_id = data.get("public_id")

        if not public_id:
            return Response({"success": False, "error": "public_id"}, status=400)

        try:
            referred_user = User.objects.get(public_id=public_id)
            try:
                user_plan = Plan.objects.get(user=referred_user, is_active = True)
                accepted_plans = ['businessgo','businessplus','premium','prime']
                if user_plan.name.lower() not in accepted_plans:
                    return Response({"status": 'error', "error": "Referral's plan does not qualify"}, status=400)
            except ObjectDoesNotExist:
                    return Response({"status": 'error', "error": "Referral's plan does not qualify"}, status=400)
        except User.DoesNotExist:
            return Response({"success": False, "error": "User not found"}, status=404)
        partner,_ = Partner.objects.get_or_create(user=request.user)
        referral, created = Referral.objects.get_or_create(
            partner=partner,
            referred_user=referred_user,
            defaults={
                "active": True
            }
        )

        if not created:
            return Response({"success": False, "error": "Referral already added"}, status=400)

        return Response({"status": 'success'},status=200)


def paginate_queryset(queryset, request, page_size=10):
    page = int(request.GET.get("page", 1))
    start = (page - 1) * page_size
    end = start + page_size

    return {
        "count": queryset.count(),
        "page": page,
        "page_size": page_size,
        "items": queryset[start:end]
    }





class PartnerReferralsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        partner = get_object_or_404(Partner, user=request.user)

        qs = (
            partner.referrals
            .select_related("referred_user")
            .prefetch_related("commissions")
            .order_by("-created_at")
        )

        paginated = paginate_queryset(qs, request)

        results = []
        for r in paginated["items"]:
            commission_qs = r.commissions.all()

            commission_count = commission_qs.count()
            amount_earned = (
                commission_qs.aggregate(total=Sum("amount"))["total"] or 0
            )
            plans = Plan.objects.filter(
            user=r.referred_user).order_by('date_time_added')
            plan=False
            if plans:
                plan = plans.last()
                plan = PlanSerializer(plan,many=False).data
            else:
                plan = {'name':'free'}
    
            results.append({
                "id": r.id,
                "public_id": r.referred_user.public_id,
                "plan":plan['name'],
                "commission_count": commission_count,
                "amount_earned": amount_earned,
                "status": 'active' if commission_count < 12 else 'inactive',
                "created_at": r.created_at,
            })

        return Response({
            "status": "success",
            "meta": {
                "count": paginated["count"],
                "page": paginated["page"],
                "page_size": paginated["page_size"],
            },
            "results": results,
        })



class PartnerPayoutsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        partner = get_object_or_404(Partner, user=request.user)

        qs = partner.payouts.prefetch_related("commissions").order_by("-created_at")
        paginated = paginate_queryset(qs, request)

        results = [
            {
                "id": p.id,
                "reference": p.reference,
                "amount": float(p.total_amount),
                "status": p.status,
                "created_at": p.created_at,
            }
            for p in paginated["items"]
        ]

        return Response({
            "count": paginated["count"],
            "page": paginated["page"],
            "page_size": paginated["page_size"],
            "results": results
        })


class PartnerCommissionsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        partner = get_object_or_404(Partner, user=request.user)

        qs = (
            Commission.objects
            .filter(referral__partner=partner)
            .select_related("referral__referred_user", "invoice")
            .order_by("-created_at")
        )

        paginated = paginate_queryset(qs, request)

        results = [
            {
                "id": c.id,
                "referral_email": c.referral.referred_user.email,
                "invoice_id": c.invoice.id if c.invoice else None,
                "amount": float(c.amount),
                "status": "paid" if c.paid else "pending",
                "created_at": c.created_at,
            }
            for c in paginated["items"]
        ]

        return Response({
            "count": paginated["count"],
            "page": paginated["page"],
            "page_size": paginated["page_size"],
            "results": results
        })



class PartnerDashboardView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        partner = get_object_or_404(Partner, user=request.user)

        total_earned = (
            Commission.objects
            .filter(referral__partner=partner, paid=True)
            .aggregate(total=Sum("amount"))["total"] or 0
        )

        current_balance = (
            Commission.objects
            .filter(referral__partner=partner, paid=False)
            .aggregate(total=Sum("amount"))["total"] or 0
        )

        today = timezone.now().date()
        start = partner.joined_at.date().replace(day=1)

        months = []
        earnings = []

        current = start
        while current <= today:
            next_month = (current + timedelta(days=32)).replace(day=1)

            monthly_total = (
                Commission.objects
                .filter(
                    referral__partner=partner,
                    paid=True,
                    created_at__date__gte=current,
                    created_at__date__lt=next_month
                )
                .aggregate(total=Sum("amount"))["total"] or 0
            )

            months.append(current.strftime("%b %Y"))
            earnings.append(float(monthly_total))
            current = next_month

        return Response({
            "summary": {
                "total_earned": float(total_earned),
                "current_balance": float(current_balance),
            },
            "chart": {
                "months": months,
                "monthly_earnings": earnings,
            }
        })
