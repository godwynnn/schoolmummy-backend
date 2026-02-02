from django.db import models
from apps.authentication.models import User
from apps.academy.models import School,SchoolClass
from apps.student.models import StudentSchoolProfile
from apps.utils.uuid_generator import generate_custom_id

# Create your models here.
class ParentProfile(models.Model):
    id = models.CharField(
        primary_key=True,
        max_length=50,
        default=generate_custom_id,
        editable=False,
    )
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="parent_profile")
    phone = models.CharField(max_length=20, blank=True)
    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Parent: {self.user.email}"
    



# parents/models.py
class ParentChild(models.Model):
    id = models.CharField(
        primary_key=True,
        max_length=50,
        default=generate_custom_id,
        editable=False,
    )

    parent = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="children_links",
    )
    child = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="parent_links",
    )

    relationship = models.CharField(max_length=50)  # father, mother, guardian
    is_primary = models.BooleanField(default=False)
    password=models.CharField(max_length=100,null=True)

    approved = models.BooleanField(default=False)
    approved_at = models.DateTimeField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("parent", "child")


class AdmissionRequest(models.Model):
    id = models.CharField(
        primary_key=True,
        max_length=50,
        default=generate_custom_id,
        editable=False,
    )
    STATUS=(
        ('pending','pending'),
        ('approved','approved'),
        ('rejected','rejected'),
    )
    parent = models.ForeignKey(User, on_delete=models.CASCADE,null=True,related_name='parent_admission')
    child = models.ForeignKey(User, on_delete=models.CASCADE,null=True,related_name='child_admission')
    approved=models.BooleanField(default=False)
    status=models.CharField(max_length=50,null=True,blank=True, choices=STATUS,default='pending')
    school = models.ForeignKey(School, on_delete=models.CASCADE,null=True)
    school_class=models.ForeignKey(SchoolClass,on_delete=models.CASCADE,null=True) 
    created_at = models.DateTimeField(auto_now_add=True)





# parents/models.py
class ParentAccessRequest(models.Model):
    id = models.CharField(
        primary_key=True,
        max_length=50,
        default=generate_custom_id,
        editable=False,
    )
    parent = models.ForeignKey(User, on_delete=models.CASCADE,related_name='parent_access')
    child = models.ForeignKey(User, on_delete=models.CASCADE,related_name='child_access')
    school_class = models.ForeignKey(SchoolClass, on_delete=models.CASCADE,null=True,blank=True)
    student_school = models.ForeignKey(StudentSchoolProfile, on_delete=models.CASCADE,null=True,blank=True)
    school = models.ForeignKey(School, on_delete=models.CASCADE,null=True,blank=True)


    status = models.CharField(
        max_length=20,
        choices=(
            ("pending", "pending"),
            ("approved", "approved"),
            ("rejected", "rejected"),
        ),
        default="pending",
    )

    reason = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
