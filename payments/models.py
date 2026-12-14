from decimal import Decimal, ROUND_HALF_UP
from django.conf import settings
from django.db import models
from core.models import PlatformSetting


class Payment(models.Model):
    class PaymentMethod(models.TextChoices):
        CASH = "cash", "Cash"
        ORANGE_MONEY = "orange_money", "Orange Money"
        AFRIMONEY = "afrimoney", "Afrimoney"
        BANK_TRANSFER = "bank_transfer", "Bank Transfer"

    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        VERIFIED = "verified", "Verified"
        REFUNDED = "refunded", "Refunded"

    booking = models.ForeignKey(
        "bookings.Booking", on_delete=models.CASCADE, related_name="payments"
    )
    payment_method = models.CharField(
        max_length=20, choices=PaymentMethod.choices, default=PaymentMethod.CASH
    )
    reference_number = models.CharField(max_length=100, blank=True)
    gross_amount_nle = models.DecimalField(max_digits=12, decimal_places=2)
    commission_rate = models.DecimalField(max_digits=5, decimal_places=2, editable=False)
    commission_amount_nle = models.DecimalField(max_digits=12, decimal_places=2, editable=False)
    expert_net_nle = models.DecimalField(max_digits=12, decimal_places=2, editable=False)
    status = models.CharField(max_length=15, choices=Status.choices, default=Status.PENDING)
    recorded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True
    )
    paid_at = models.DateTimeField(auto_now_add=True)

    def _resolve_commission_rate(self) -> Decimal:
        cat_rate = getattr(self.booking.category, "commission_rate_override", None)
        if cat_rate is not None:
            return Decimal(str(cat_rate))
        setting = PlatformSetting.objects.first()
        return Decimal(str(setting.default_commission_percent)) if setting else Decimal("10.00")

    def save(self, *args, **kwargs):
        rate = self._resolve_commission_rate()
        gross = Decimal(str(self.gross_amount_nle))
        commission = (gross * rate / Decimal("100")).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        net = (gross - commission).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        self.commission_rate = rate
        self.commission_amount_nle = commission
        self.expert_net_nle = net
        super().save(*args, **kwargs)

    def __str__(self):
        return f"NLe {self.gross_amount_nle} ({self.get_payment_method_display()})"
