from decimal import Decimal
from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models, transaction
from django.utils import timezone


class Booking(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        ACCEPTED = "accepted", "Accepted"
        QUOTED = "quoted", "Quoted"
        CONFIRMED = "confirmed", "Confirmed"
        IN_PROGRESS = "in_progress", "In Progress"
        COMPLETED = "completed", "Completed"
        CANCELLED = "cancelled", "Cancelled"
        DISPUTED = "disputed", "Disputed"

    ALLOWED_TRANSITIONS = {
        Status.PENDING: {Status.ACCEPTED, Status.QUOTED, Status.CANCELLED},
        Status.ACCEPTED: {Status.CONFIRMED, Status.IN_PROGRESS, Status.CANCELLED},
        Status.QUOTED: {Status.CONFIRMED, Status.CANCELLED},
        Status.CONFIRMED: {Status.IN_PROGRESS, Status.CANCELLED, Status.DISPUTED},
        Status.IN_PROGRESS: {Status.COMPLETED, Status.DISPUTED},
        Status.DISPUTED: {Status.IN_PROGRESS, Status.COMPLETED, Status.CANCELLED},
        Status.COMPLETED: set(),
        Status.CANCELLED: set(),
    }

    reference_code = models.CharField(max_length=20, unique=True, editable=False)
    customer = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="customer_bookings"
    )
    expert = models.ForeignKey(
        "accounts.ExpertProfile", on_delete=models.PROTECT, related_name="expert_bookings"
    )
    category = models.ForeignKey("services.Category", on_delete=models.PROTECT)
    service = models.ForeignKey(
        "services.ExpertService", on_delete=models.SET_NULL, null=True, blank=True
    )
    problem_title = models.CharField(max_length=150)
    problem_description = models.TextField()
    location = models.ForeignKey("core.Location", on_delete=models.PROTECT)
    street_address = models.CharField(max_length=255)
    preferred_date = models.DateField()
    preferred_time = models.TimeField(null=True, blank=True)
    estimated_budget_nle = models.DecimalField(
        max_digits=12, decimal_places=2, null=True, blank=True
    )
    agreed_amount_nle = models.DecimalField(
        max_digits=12, decimal_places=2, null=True, blank=True
    )
    status = models.CharField(
        max_length=20, choices=Status.choices, default=Status.PENDING, db_index=True
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def save(self, *args, **kwargs):
        if not self.reference_code:
            year = timezone.now().year
            last_id = (Booking.objects.order_by("-id").values_list("id", flat=True).first() or 0) + 1
            self.reference_code = f"ME-{year}-{last_id:05d}"
        super().save(*args, **kwargs)

    def available_next_statuses(self):
        allowed = self.ALLOWED_TRANSITIONS.get(self.status, set())
        return [(val, label) for val, label in self.Status.choices if val in allowed]

    @transaction.atomic
    def transition_to(self, new_status: str, changed_by, note: str = ""):
        if new_status not in self.ALLOWED_TRANSITIONS.get(self.status, set()):
            raise ValidationError(f"Cannot move booking from {self.status} to {new_status}.")
        old_status = self.status
        self.status = new_status
        self.save(update_fields=["status", "updated_at"])
        if new_status == self.Status.COMPLETED and old_status != self.Status.COMPLETED:
            self.expert.completed_jobs_count += 1
            self.expert.save(update_fields=["completed_jobs_count"])
        BookingStatusHistory.objects.create(
            booking=self,
            old_status=old_status,
            new_status=new_status,
            changed_by=changed_by,
            note=note,
        )

    def __str__(self):
        return f"{self.reference_code} — {self.problem_title}"


class BookingAttachment(models.Model):
    booking = models.ForeignKey(Booking, on_delete=models.CASCADE, related_name="attachments")
    file = models.FileField(upload_to="booking_attachments/")
    uploaded_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)


class Quotation(models.Model):
    class QuoteStatus(models.TextChoices):
        SENT = "sent", "Sent"
        ACCEPTED = "accepted", "Accepted"
        DECLINED = "declined", "Declined"

    booking = models.ForeignKey(Booking, on_delete=models.CASCADE, related_name="quotations")
    work_summary = models.TextField()
    labour_cost_nle = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    material_cost_nle = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    additional_cost_nle = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    total_amount_nle = models.DecimalField(max_digits=12, decimal_places=2, editable=False)
    estimated_duration = models.CharField(max_length=80)
    valid_until = models.DateField()
    status = models.CharField(max_length=15, choices=QuoteStatus.choices, default=QuoteStatus.SENT)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def save(self, *args, **kwargs):
        self.total_amount_nle = (
            Decimal(str(self.labour_cost_nle))
            + Decimal(str(self.material_cost_nle))
            + Decimal(str(self.additional_cost_nle))
        )
        super().save(*args, **kwargs)

    def __str__(self):
        return f"Quote NLe {self.total_amount_nle} for {self.booking.reference_code}"


class BookingMessage(models.Model):
    booking = models.ForeignKey(Booking, on_delete=models.CASCADE, related_name="messages")
    sender = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    body = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at"]


class BookingStatusHistory(models.Model):
    booking = models.ForeignKey(Booking, on_delete=models.CASCADE, related_name="status_history")
    old_status = models.CharField(max_length=20)
    new_status = models.CharField(max_length=20)
    changed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    note = models.TextField(blank=True)
    changed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-changed_at"]
