from django.db import models


class Category(models.Model):
    name = models.CharField(max_length=120, unique=True)
    slug = models.SlugField(max_length=140, unique=True)
    parent = models.ForeignKey(
        "self", on_delete=models.CASCADE, null=True, blank=True, related_name="subcategories"
    )
    description = models.TextField(blank=True)
    icon_class = models.CharField(max_length=60, default="bi-tools")
    commission_rate_override = models.DecimalField(
        max_digits=5, decimal_places=2, null=True, blank=True
    )
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["name"]
        verbose_name_plural = "Categories"

    def __str__(self):
        return self.name


class SolutionKeyword(models.Model):
    keyword = models.CharField(max_length=100, db_index=True)
    category = models.ForeignKey(
        Category, on_delete=models.CASCADE, related_name="solution_keywords"
    )
    weight = models.PositiveIntegerField(default=1)

    class Meta:
        ordering = ["-weight", "keyword"]

    def __str__(self):
        return f"{self.keyword} -> {self.category.name}"


class ExpertService(models.Model):
    class PricingType(models.TextChoices):
        FIXED = "fixed", "Fixed Price"
        HOURLY = "hourly", "Hourly Rate"
        DAILY = "daily", "Daily Rate"
        STARTING_FROM = "starting_from", "Starting Price"
        QUOTE_AFTER_INSPECTION = "quote_after_inspection", "Quote After Inspection"

    expert = models.ForeignKey(
        "accounts.ExpertProfile", on_delete=models.CASCADE, related_name="services"
    )
    category = models.ForeignKey(
        Category, on_delete=models.PROTECT, related_name="services"
    )
    title = models.CharField(max_length=160)
    description = models.TextField()
    pricing_type = models.CharField(
        max_length=30, choices=PricingType.choices, default=PricingType.STARTING_FROM
    )
    base_price_nle = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    service_areas = models.ManyToManyField("core.Location", blank=True, related_name="services")
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.title} ({self.expert.full_name})"


class ServiceImage(models.Model):
    service = models.ForeignKey(
        ExpertService, on_delete=models.CASCADE, related_name="images"
    )
    image = models.ImageField(upload_to="services/")
    caption = models.CharField(max_length=150, blank=True)

    def __str__(self):
        return self.caption or f"Image for {self.service.title}"
