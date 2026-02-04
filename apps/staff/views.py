import threading

from django.core.exceptions import ObjectDoesNotExist
from django.template.loader import render_to_string

from apps.instructor.models import TeacherSchoolProfile
from apps.utils.email_sender import resend_sendmail
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status

from apps.staff.models import Staff, StaffInvite
from apps.staff.serializers import StaffInviteSerializer


class StaffInviteView(APIView):
    permission_classes = ([IsAuthenticated])

    def get(self, request):
        try:
            invitation = StaffInvite.objects.get(
                id=request.GET.get("invite_id")
            )
            serialized_invitation = StaffInviteSerializer(
                invitation, many=False
            ).data

            return Response(
                {
                    "invitation": serialized_invitation,
                    "status": "success",
                },
                status=status.HTTP_202_ACCEPTED,
            )

        except ObjectDoesNotExist:
            return Response(
                {
                    "error": "Invitation not found",
                    "status": "error",
                },
                status=status.HTTP_404_NOT_FOUND,
            )

    def post(self, request):
        action = request.data["action"]

        try:
            invitation = StaffInvite.objects.get(
                id=request.data["invite_id"],
                email=request.user.email,
                is_accepted=False,
                is_rejected=False,
                is_deleted=False,
            )
        except ObjectDoesNotExist:
            return Response(
                {
                    "error": "Invitation not found",
                    "status": "error",
                },
                status=status.HTTP_404_NOT_FOUND,
            )

        # ---------------- ACCEPT ----------------
        if action == "accept":
            invitation.is_accepted = True

            try:
                Staff.objects.get(
                    user__email=invitation.email,
                    school=invitation.school,
                    is_active=True,
                )
                return Response(
                    {
                        "error": "Staff already added",
                        "status": "error",
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            except ObjectDoesNotExist:
                staff, _ = Staff.objects.get_or_create(
                    user=request.user,
                    school=invitation.school,
                    is_active = True,
                    defaults={"roles": invitation.roles},
                )
                if invitation.roles.filter(code__iexact="teacher").exists():
                    teacher_exists = TeacherSchoolProfile.objects.filter(
                        user__email=invitation.email,
                        school=invitation.school,
                        is_deleted=False,
                    ).exists()

                    if not teacher_exists:
                        TeacherSchoolProfile.objects.get_or_create(
                            user=request.user,
                            school=invitation.school,
                            defaults={"is_deleted": False},
                        )
                      
                join_email_template = "staff/invitation_accepted_email.html"
                context = {
                    "staff": request.user,
                    "admin": invitation.school.user,
                    "school": invitation.school,
                }

                message = render_to_string(join_email_template, context)
                subject = "Invitation Accepted - SchoolMummy"

                threading.Thread(
                    target=resend_sendmail,
                    args=(
                        subject,
                        [invitation.school.user.email],
                        message,
                    ),
                ).start()

        # ---------------- REJECT ----------------
        elif action == "reject":
            invitation.is_rejected = True

            join_email_template = "staff/invitation_rejected_email.html"
            context = {
                "staff": request.user,
                "admin": invitation.school.user,
                "school": invitation.school,
            }

            message = render_to_string(join_email_template, context)
            subject = "Invitation Rejected - SchoolMummy"

            threading.Thread(
                target=resend_sendmail,
                args=(
                    subject,
                    [invitation.school.user.email],
                    message,
                ),
            ).start()

        invitation.save()

        return Response(
            {
                "status": "success",
                "is_accepted": action == "accept",
            },
            status=status.HTTP_202_ACCEPTED,
        )
