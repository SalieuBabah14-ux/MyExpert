from decimal import Decimal
from django.conf import settings
from django.db import models


class Location(models.Model):
    city = models.CharField(max_length=100)
    area_name = models.CharField(max_length=120)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["city", "area_name"]
        unique_together = ("city", "area_name")

    def __str__(self):
        return f"{self.area_name}, {self.city}"


class PlatformSetting(models.Model):
    brand_name = models.CharField(max_length=100, default="My Expert")
    tagline = models.CharField(max_length=200, default="Find an Expert. Solve It with Ease.")
    currency_code = models.CharField(max_length=10, default="NLe")
    default_commission_percent = models.DecimalField(
        max_digits=5, decimal_places=2, default=Decimal("10.00")
    )
    support_phone = models.CharField(max_length=30, default="+232 76 000 000")
    support_whatsapp = models.CharField(max_length=30, default="+232 76 000 000")
    support_email = models.EmailField(default="support@myexpert.sl")

    def __str__(self):
        return f"{self.brand_name} Settings"


class Notification(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="notifications"
    )
    title = models.CharField(max_length=140)
    message = models.TextField()
    link_url = models.CharField(max_length=255, blank=True)
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.title


class AuditLog(models.Model):
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True
    )
    action = models.CharField(max_length=120)
    target_model = models.CharField(max_length=80, blank=True)
    target_id = models.CharField(max_length=50, blank=True)
    details = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.action} ({self.created_at:%Y-%m-%d %H:%M})"
