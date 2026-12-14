from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from accounts.models import ExpertProfile
from core.models import Location
from feedback.models import Review
from .models import Category, ExpertService


def service_directory(request):
    categories = Category.objects.filter(is_active=True, parent__isnull=True)
    services = ExpertService.objects.select_related(
        "expert", "expert__location", "category"
    ).filter(is_active=True)
    return render(
        request,
        "public/services_directory.html",
        {"categories": categories, "services": services},
    )


def category_detail(request, slug):
    category = get_object_or_404(Category, slug=slug, is_active=True)
    services = ExpertService.objects.select_related("expert", "expert__location").filter(
        category=category, is_active=True
    )
    return render(
        request,
        "public/category_detail.html",
        {"category": category, "services": services},
    )


def expert_profile_detail(request, expert_id):
    expert = get_object_or_404(ExpertProfile.objects.select_related("user", "location"), id=expert_id)
    services = ExpertService.objects.filter(expert=expert, is_active=True)
    reviews = Review.objects.select_related("customer", "booking").filter(
        expert=expert, is_visible=True
    ).order_by("-created_at")
    return render(
        request,
        "public/expert_detail.html",
        {"expert": expert, "services": services, "reviews": reviews},
    )


@login_required
def add_service(request):
    expert = get_object_or_404(ExpertProfile, user=request.user)
    categories = Category.objects.filter(is_active=True)
    locations = Location.objects.filter(is_active=True)
    if request.method == "POST":
        title = request.POST.get("title", "").strip()
        category_id = request.POST.get("category")
        pricing_type = request.POST.get("pricing_type", ExpertService.PricingType.STARTING_FROM)
        base_price_nle = request.POST.get("base_price_nle") or "0"
        description = request.POST.get("description", "").strip()
        area_ids = request.POST.getlist("service_areas")
        if title and category_id:
            cat = get_object_or_404(Category, id=category_id)
            srv = ExpertService.objects.create(
                expert=expert,
                category=cat,
                title=title,
                pricing_type=pricing_type,
                base_price_nle=base_price_nle,
                description=description,
            )
            if area_ids:
                srv.service_areas.set(Location.objects.filter(id__in=area_ids))
            messages.success(request, "Service listing added.")
            return redirect("accounts:expert_dashboard")
        messages.error(request, "Please provide a service title and category.")
    return render(
        request,
        "expert/add_service.html",
        {
            "categories": categories,
            "locations": locations,
            "pricing_types": ExpertService.PricingType.choices,
        },
    )


@login_required
def toggle_service_active(request, service_id):
    expert = get_object_or_404(ExpertProfile, user=request.user)
    srv = get_object_or_404(ExpertService, id=service_id, expert=expert)
    if request.method == "POST":
        srv.is_active = not srv.is_active
        srv.save(update_fields=["is_active"])
        messages.info(request, f"Service '{srv.title}' updated.")
    return redirect("accounts:expert_dashboard")
