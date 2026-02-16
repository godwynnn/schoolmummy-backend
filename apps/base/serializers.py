from datetime import timedelta
from rest_framework import serializers
from django.core.exceptions import ObjectDoesNotExist
from django.utils import timezone
from django.db.models import Q
from apps.academy.models import Branding, School
from apps.academy.serializers import BrandingSerializer
from apps.account.models import Plan
from apps.account.serializers import PlanSerializer
from apps.pay.models import Invoice



class SchoolSerializer(serializers.ModelSerializer):
    class Meta:
        model = School
        fields = '__all__'

    def to_representation(self, instance):
        data = super().to_representation(instance)

        # ✅ Inject structured distance object if annotated
        if hasattr(instance, "distance") and instance.distance is not None:
            km = round(float(instance.distance), 2)

            # Realistic average speeds
            WALK_SPEED_KMH = 5
            DRIVE_SPEED_KMH = 35

            walk_minutes = int(round((km / WALK_SPEED_KMH) * 60))
            drive_minutes = int(round((km / DRIVE_SPEED_KMH) * 60))

            data["distance"] = {
                "km": km,
                "walk_time": self._format_minutes(walk_minutes),
                "drive_time": self._format_minutes(drive_minutes),
            }

        # Branding
        data['branding'] = BrandingSerializer(
            Branding.objects.get_or_create(school=instance)[0]
        ).data

        # Plan
        try:
            plan_obj = Plan.objects.get(user=instance.user, is_active=True)
            plan = PlanSerializer(plan_obj, many=False).data
        except ObjectDoesNotExist:
            plan = {"name": "free"}

        data['plan'] = plan

        # Unpaid invoices
        seven_days_ago = timezone.now().date() - timedelta(days=7)

        data["unpaid_invoices"] = Invoice.objects.filter(
            user=instance.user,
            items__item_type="subscription",
            items__expiry_date__lt=seven_days_ago,
            items__is_paid=False,
        ).filter(
            Q(payment__is_paid=False) | Q(payment=None)
        ).distinct().exists()

        return data

    # ✅ Helper method for formatting time
    def _format_minutes(self, minutes):
        if minutes < 60:
            return f"{minutes} min" if minutes == 1 else f"{minutes} mins"

        hours = minutes // 60
        remaining = minutes % 60

        if remaining == 0:
            return f"{hours} hr" if hours == 1 else f"{hours} hrs"

        return f"{hours} hr {remaining} mins"
