from django.db import models

from apps.academy.models import School
from apps.authentication.models import User
from apps.utils.uuid_generator import generate_custom_id

# Create your models here.


class Role(models.Model):
    class Code(models.TextChoices):
        ADMIN = "ADMIN", "Admin"
        ACCESS_CONTROL = "ACCESS_CONTROL", "Access Control"
        BURSAR = "BURSAR", "Bursar"
        SECRETARY = "SECRETARY", "Secretary"
        RECEPTIONIST = "RECEPTIONIST", "Receptionist"
        TEACHER = "TEACHER", "Teacher"

    code = models.CharField(
        max_length=30,
        choices=Code.choices,
        unique=True
    )

    def __str__(self):
        return self.get_code_display()


class Staff(models.Model):
    id = models.CharField(
        primary_key=True,
        max_length=50,
        default=generate_custom_id,
        editable=False,
    )

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="staff_profiles"
    )

    school = models.ForeignKey(
        School,
        on_delete=models.CASCADE,
        related_name="staff"
    )

    roles = models.ManyToManyField(
        Role,
        related_name="staff_members",
        blank=True
    )

    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("user", "school")
        ordering = ["created_at"]

    def __str__(self):
        roles = ", ".join(r.get_code_display() for r in self.roles.all())
        return f"{self.user} – {roles} @ {self.school}"

    


class StaffInvite(models.Model):
    id = models.CharField(
        primary_key=True,
        max_length=50,
        default=generate_custom_id,
        editable=False,
    )
    email = models.EmailField()
    school = models.ForeignKey(
        School,
        on_delete=models.CASCADE
    )

    roles = models.ManyToManyField(
        Role,
        blank=True
    )

    invited_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name="staff_invites_sent"
    )

    is_accepted = models.BooleanField(default=False)
    is_rejected = models.BooleanField(default=False)
    is_deleted = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)


    def __str__(self):
        return f"{self.email} → {self.school} ({self.role})"