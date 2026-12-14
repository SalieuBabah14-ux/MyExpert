from decimal import Decimal
from django.conf import settings
from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    class Role(models.TextChoices):
        CUSTOMER = "customer", "Customer"
        EXPERT = "expert", "Expert / Service Provider"
        ADMIN = "admin", "Administrator"

    email = models.EmailField(unique=True)
    phone = models.CharField(max_length=30, unique=True)
    whatsapp_number = models.CharField(max_length=30, blank=True)
    role = models.CharField(max_length=20, choices=Role.choices, default=Role.CUSTOMER)
    is_verified = models.BooleanField(default=False)

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["username", "phone"]

    def __str__(self):
        return f"{self.email} ({self.get_role_display()})"


class CustomerProfile(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="customer_profile"
    )
    full_name = models.CharField(max_length=150)
    location = models.ForeignKey(
        "core.Location", on_delete=models.SET_NULL, null=True, blank=True
    )
    street_address = models.CharField(max_length=255, blank=True)
    avatar = models.ImageField(upload_to="avatars/customers/", null=True, blank=True)

    def __str__(self):
        return self.full_name


class ExpertProfile(models.Model):
    class VerificationStatus(models.TextChoices):
        PENDING = "pending", "Pending Verification"
        VERIFIED = "verified", "Verified"
        REJECTED = "rejected", "Rejected"
        SUSPENDED = "suspended", "Suspended"

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="expert_profile"
    )
    full_name = models.CharField(max_length=150)
    gender = models.CharField(max_length=20, blank=True)
    professional_title = models.CharField(max_length=150)
    bio = models.TextField(blank=True)
    years_experience = models.PositiveIntegerField(default=1)
    location = models.ForeignKey(
        "core.Location", on_delete=models.SET_NULL, null=True, blank=True
    )
    verification_status = models.CharField(
        max_length=20,
        choices=VerificationStatus.choices,
        default=VerificationStatus.PENDING,
        db_index=True,
    )
    is_featured = models.BooleanField(default=False)
    rating_avg = models.DecimalField(max_digits=3, decimal_places=2, default=Decimal("0.00"))
    completed_jobs_count = models.PositiveIntegerField(default=0)
    avatar = models.ImageField(upload_to="avatars/experts/", null=True, blank=True)

    def __str__(self):
        return f"{self.full_name} — {self.professional_title}"


class ExpertDocument(models.Model):
    class DocType(models.TextChoices):
        NATIONAL_ID = "national_id", "National ID / Verification Doc"
        CERTIFICATE = "certificate", "Qualification / Certificate"
        PORTFOLIO = "portfolio", "Past Work / Portfolio Photo"

    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        APPROVED = "approved", "Approved"
        REJECTED = "rejected", "Rejected"

    expert = models.ForeignKey(
        ExpertProfile, on_delete=models.CASCADE, related_name="documents"
    )
    doc_type = models.CharField(max_length=20, choices=DocType.choices)
    file = models.FileField(upload_to="expert_verifications/")
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    uploaded_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.expert.full_name} - {self.get_doc_type_display()}"
