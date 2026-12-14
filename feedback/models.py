from django.conf import settings
from django.db import models
from django.db.models import Avg


class Review(models.Model):
    booking = models.OneToOneField(
        "bookings.Booking", on_delete=models.CASCADE, related_name="review"
    )
    customer = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="given_reviews"
    )
    expert = models.ForeignKey(
        "accounts.ExpertProfile", on_delete=models.CASCADE, related_name="reviews"
    )
    rating = models.PositiveSmallIntegerField()
    comment = models.TextField(blank=True)
    is_visible = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        avg = Review.objects.filter(expert=self.expert, is_visible=True).aggregate(a=Avg("rating"))["a"] or 0
        self.expert.rating_avg = round(avg, 2)
        self.expert.save(update_fields=["rating_avg"])

    def __str__(self):
        return f"{self.rating}/5 for {self.expert.full_name}"


class Complaint(models.Model):
    class Status(models.TextChoices):
        OPEN = "open", "Open"
        INVESTIGATING = "investigating", "Investigating"
        RESOLVED = "resolved", "Resolved"
        CLOSED = "closed", "Closed"

    booking = models.ForeignKey(
        "bookings.Booking", on_delete=models.CASCADE, related_name="complaints"
    )
    raised_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    subject = models.CharField(max_length=150)
    description = models.TextField()
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.OPEN)
    resolution_note = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.subject} ({self.get_status_display()})"
