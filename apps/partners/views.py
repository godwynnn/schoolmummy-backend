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
from django.db.models import Q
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
                "full_name": User.objects.get(id=r.referred_user.id).get_full_name(),
                "plan":plan['name'],
                "commission_count": commission_count,
                "amount_earned": amount_earned,
                "active": r.active,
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

        qs = (
            partner.payouts
            .select_related("transfer")
            .prefetch_related("commissions")
            .order_by("-created_at")
        )

        paginated = paginate_queryset(qs, request)

        results = []
        for payout in paginated["items"]:
            transfer = payout.transfer

            results.append({
                "id": payout.id,
                "reference": payout.reference,
                "amount": float(payout.total_amount),
                "status": (
                    transfer.status
                    if transfer
                    else "pending"
                ),
                "created_at": payout.created_at,
            })

        return Response({
            "count": paginated["count"],
            "page": paginated["page"],
            "page_size": paginated["page_size"],
            "results": results,
        })


class PartnerCommissionsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        partner, _ = Partner.objects.get_or_create(user=request.user)

        qs = (
            Commission.objects
            .filter(referral__partner=partner)
            .select_related(
                "referral__referred_user",
                "invoice",
                "payout__transfer",
            )
            .order_by("-created_at")
        )

        paginated = paginate_queryset(qs, request)

        results = []
        for commission in paginated["items"]:
            payout = commission.payout
            transfer = payout.transfer if payout else None

            is_paid = bool(transfer and transfer.is_approved)

            results.append({
                "id": commission.id,
                "full_name": User.objects.get(id=commission.referral.referred_user.id).get_full_name(),
                "invoice_id": commission.invoice.id if commission.invoice else None,
                "amount": float(commission.amount),
                "status": is_paid,
                "created_at": commission.created_at,
            })

        return Response({
            "count": paginated["count"],
            "page": paginated["page"],
            "page_size": paginated["page_size"],
            "results": results,
        })



class PartnerCommissionsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        partner, _ = Partner.objects.get_or_create(user=request.user)

        qs = (
            Commission.objects
            .filter(referral__partner=partner)
            .select_related(
                "referral__referred_user",
                "invoice",
                "payout__transfer",  # FK-safe
            )
            .order_by("-created_at")
        )

        paginated = paginate_queryset(qs, request)

        results = []
        for commission in paginated["items"]:
            payout = commission.payout
            transfer = payout.transfer if payout else None

            is_paid = bool(transfer and transfer.is_approved)

            results.append({
                "id": commission.id,
                "full_name": User.objects.get(id=commission.referral.referred_user.id).get_full_name(),
                "invoice_id": commission.invoice.id if commission.invoice else None,
                "amount": float(commission.amount),
                "status": "paid" if is_paid else "pending",
                "created_at": commission.created_at,
            })
        return Response({
            'status':"success",
            "count": paginated["count"],
            "page": paginated["page"],
            "page_size": paginated["page_size"],
            "results": results,
        })



class PartnerDashboardView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        partner, _ = Partner.objects.get_or_create(user=request.user)

        # ✅ All commissions for this partner
        commissions = (
            Commission.objects
            .filter(referral__partner=partner)
            .select_related("payout__transfer")
        )

        # ✅ Total earned: only commissions linked to approved transfers
        total_earned = (
            commissions
            .filter(payout__transfer__is_approved=True)
            .aggregate(total=Sum("amount"))["total"]
            or 0
        )

        # ✅ Current balance: commissions not yet in paid transfers
        current_balance = (
            commissions
            .filter(
                Q(payout__isnull=True) |
                Q(payout__transfer__isnull=True) |
                Q(payout__transfer__is_approved=False)
            )
            .aggregate(total=Sum("amount"))["total"]
            or 0
        )

        # 📊 Monthly earnings (total commissions per month)
        today = timezone.now().date()
        start = partner.joined_at.date().replace(day=1)

        months = []
        earnings = []

        current = start
        while current <= today:
            next_month = (current + timedelta(days=32)).replace(day=1)

            monthly_total = (
                commissions
                .filter(
                    created_at__gte=current,
                    created_at__lt=next_month
                )
                .aggregate(total=Sum("amount"))["total"]
                or 0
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
