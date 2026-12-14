from decimal import Decimal
from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.mail import EmailMessage
from django.db.models import Q, Sum
from django.shortcuts import get_object_or_404, redirect, render
from accounts.models import ExpertProfile, User
from bookings.models import Booking
from feedback.models import Complaint, Review
from payments.models import Payment
from services.models import Category, ExpertService, SolutionKeyword
from .models import AuditLog, Location, Notification, PlatformSetting
from .utils import log_audit, notify_user


def _match_categories(problem_query: str):
    q = (problem_query or "").strip().lower()
    if not q:
        return Category.objects.none()
    matched_ids = set()
    for kw in SolutionKeyword.objects.select_related("category").filter(category__is_active=True):
        if kw.keyword.lower() in q:
            matched_ids.add(kw.category_id)
    if not matched_ids:
        for cat in Category.objects.filter(is_active=True):
            if cat.name.lower() in q or any(
                len(w) > 3 and w in q for w in cat.name.lower().split()
            ):
                matched_ids.add(cat.id)
    return Category.objects.filter(id__in=matched_ids, is_active=True)


def home(request):
    categories = Category.objects.filter(is_active=True, parent__isnull=True)[:12]
    featured_experts = ExpertProfile.objects.select_related("user", "location").filter(
        user__is_active=True
    ).order_by("-is_featured", "-rating_avg")[:6]
    recent_reviews = Review.objects.select_related("customer", "expert", "booking").filter(
        is_visible=True
    )[:3]
    locations = Location.objects.filter(is_active=True)
    return render(
        request,
        "public/home.html",
        {
            "categories": categories,
            "featured_experts": featured_experts,
            "recent_reviews": recent_reviews,
            "locations": locations,
        },
    )


def find_a_solution(request):
    problem_query = request.GET.get("q", "").strip()
    location_id = request.GET.get("location", "").strip()
    verified_only = request.GET.get("verified", "") == "1"
    max_price = request.GET.get("max_price", "").strip()

    matched_categories = _match_categories(problem_query)
    services_qs = ExpertService.objects.select_related(
        "expert", "expert__user", "expert__location", "category"
    ).filter(is_active=True, expert__user__is_active=True)

    if matched_categories.exists():
        services_qs = services_qs.filter(category__in=matched_categories)
    elif problem_query:
        services_qs = services_qs.filter(
            Q(title__icontains=problem_query)
            | Q(description__icontains=problem_query)
            | Q(category__name__icontains=problem_query)
        )

    if location_id.isdigit():
        services_qs = services_qs.filter(
            Q(expert__location_id=int(location_id)) | Q(service_areas__id=int(location_id))
        ).distinct()

    if verified_only:
        services_qs = services_qs.filter(
            expert__verification_status=ExpertProfile.VerificationStatus.VERIFIED
        )

    if max_price:
        try:
            services_qs = services_qs.filter(base_price_nle__lte=Decimal(max_price))
        except Exception:
            pass

    locations = Location.objects.filter(is_active=True)
    return render(
        request,
        "public/find_a_solution.html",
        {
            "problem_query": problem_query,
            "selected_location": location_id,
            "verified_only": verified_only,
            "max_price": max_price,
            "matched_categories": matched_categories,
            "matching_services": services_qs,
            "locations": locations,
        },
    )


def how_it_works(request):
    return render(request, "public/how_it_works.html")


def about(request):
    return render(request, "public/about.html")


def contact(request):
    if request.method == "POST":
        name = request.POST.get("name", "").strip()
        email = request.POST.get("email", "").strip()
        message_text = request.POST.get("message", "").strip()
        if name and email and message_text:
            for admin_user in User.objects.filter(role=User.Role.ADMIN, is_active=True):
                notify_user(
                    admin_user,
                    f"Contact Inquiry from {name}",
                    f"From: {name} ({email}) — {message_text}",
                )

            platform_setting = PlatformSetting.objects.first()
            recipient = (
                (platform_setting.support_email if platform_setting and platform_setting.support_email else "")
                or getattr(settings, "DEFAULT_FROM_EMAIL", "")
                or getattr(settings, "EMAIL_HOST_USER", "")
            )
            from_email = (
                getattr(settings, "DEFAULT_FROM_EMAIL", "")
                or getattr(settings, "EMAIL_HOST_USER", "")
                or recipient
            )

            try:
                if recipient:
                    mail = EmailMessage(
                        subject=f"My Expert Contact Inquiry from {name}",
                        body=f"Name: {name}\nEmail: {email}\n\nMessage:\n{message_text}",
                        from_email=from_email,
                        to=[recipient],
                        reply_to=[email],
                    )
                    mail.send(fail_silently=False)
                messages.success(request, "Thank you! Your message has been sent to our support team.")
            except Exception as exc:
                messages.warning(
                    request,
                    f"Your message was logged for our admins, but email delivery failed ({exc}).",
                )
            return redirect("core:contact")
        messages.error(request, "Please fill in your name, email, and message.")
    return render(request, "public/contact.html")


def faq(request):
    return render(request, "public/faq.html")


@login_required
def notifications_list(request):
    items = Notification.objects.filter(user=request.user)
    return render(request, "customer/notifications.html", {"notifications": items})


@login_required
def mark_notification_read(request, notif_id):
    notif = get_object_or_404(Notification, id=notif_id, user=request.user)
    notif.is_read = True
    notif.save(update_fields=["is_read"])
    if notif.link_url:
        return redirect(notif.link_url)
    return redirect("core:notifications")


@login_required
def role_dashboard_redirect(request):
    if request.user.role == User.Role.ADMIN or request.user.is_superuser:
        return redirect("core:admin_dashboard")
    if request.user.role == User.Role.EXPERT:
        return redirect("accounts:expert_dashboard")
    return redirect("accounts:customer_dashboard")


@login_required
def admin_dashboard(request):
    if request.user.role != User.Role.ADMIN and not request.user.is_superuser:
        return redirect("core:dashboard")

    verified_payments = Payment.objects.filter(status=Payment.Status.VERIFIED)
    stats = {
        "customers_count": User.objects.filter(role=User.Role.CUSTOMER).count(),
        "experts_count": ExpertProfile.objects.count(),
        "verified_experts_count": ExpertProfile.objects.filter(
            verification_status=ExpertProfile.VerificationStatus.VERIFIED
        ).count(),
        "pending_verifications": ExpertProfile.objects.filter(
            verification_status=ExpertProfile.VerificationStatus.PENDING
        ).count(),
        "services_count": ExpertService.objects.count(),
        "bookings_count": Booking.objects.count(),
        "completed_bookings": Booking.objects.filter(status=Booking.Status.COMPLETED).count(),
        "cancelled_bookings": Booking.objects.filter(status=Booking.Status.CANCELLED).count(),
        "open_complaints": Complaint.objects.exclude(status=Complaint.Status.CLOSED).count(),
        "total_payments_nle": verified_payments.aggregate(t=Sum("gross_amount_nle"))["t"] or Decimal("0.00"),
        "total_commission_nle": verified_payments.aggregate(t=Sum("commission_amount_nle"))["t"] or Decimal("0.00"),
    }
    experts = ExpertProfile.objects.select_related("user", "location").prefetch_related("documents").all()
    users_list = User.objects.all().order_by("-date_joined")[:20]
    recent_bookings = Booking.objects.select_related("customer", "expert", "category").order_by("-created_at")[:15]
    payments_list = Payment.objects.select_related("booking", "booking__expert").order_by("-paid_at")[:15]
    complaints_list = Complaint.objects.select_related("booking", "raised_by").order_by("-created_at")[:10]
    audit_logs = AuditLog.objects.select_related("actor")[:12]
    platform_setting = PlatformSetting.objects.first() or PlatformSetting.objects.create()

    return render(
        request,
        "admin_panel/dashboard.html",
        {
            "stats": stats,
            "experts": experts,
            "users_list": users_list,
            "recent_bookings": recent_bookings,
            "payments_list": payments_list,
            "complaints_list": complaints_list,
            "audit_logs": audit_logs,
            "platform_setting": platform_setting,
        },
    )


@login_required
def admin_verify_expert(request, expert_id):
    if request.user.role != User.Role.ADMIN and not request.user.is_superuser:
        return redirect("core:dashboard")
    expert = get_object_or_404(ExpertProfile, id=expert_id)
    if request.method == "POST":
        action = request.POST.get("action")
        if action in {
            ExpertProfile.VerificationStatus.VERIFIED,
            ExpertProfile.VerificationStatus.REJECTED,
            ExpertProfile.VerificationStatus.SUSPENDED,
        }:
            expert.verification_status = action
            expert.is_featured = request.POST.get("is_featured") == "1"
            expert.save(update_fields=["verification_status", "is_featured"])
            expert.user.is_verified = action == ExpertProfile.VerificationStatus.VERIFIED
            expert.user.save(update_fields=["is_verified"])
            notify_user(
                expert.user,
                "Expert Verification Update",
                f"Your expert profile status is now: {expert.get_verification_status_display()}.",
                "/accounts/expert/dashboard/",
            )
            log_audit(
                request.user,
                f"Expert status set to {action}",
                "ExpertProfile",
                expert.id,
                expert.full_name,
            )
            messages.success(request, f"Updated {expert.full_name} to {expert.get_verification_status_display()}.")
    return redirect("core:admin_dashboard")


@login_required
def admin_toggle_user(request, user_id):
    if request.user.role != User.Role.ADMIN and not request.user.is_superuser:
        return redirect("core:dashboard")
    target = get_object_or_404(User, id=user_id)
    if request.method == "POST" and target != request.user:
        target.is_active = not target.is_active
        target.save(update_fields=["is_active"])
        state = "activated" if target.is_active else "suspended"
        log_audit(request.user, f"User {state}", "User", target.id, target.email)
        messages.success(request, f"User {target.email} has been {state}.")
    return redirect("core:admin_dashboard")


@login_required
def admin_update_settings(request):
    if request.user.role != User.Role.ADMIN and not request.user.is_superuser:
        return redirect("core:dashboard")
    setting = PlatformSetting.objects.first() or PlatformSetting.objects.create()
    if request.method == "POST":
        rate = request.POST.get("default_commission_percent")
        phone = request.POST.get("support_phone", "").strip()
        whatsapp = request.POST.get("support_whatsapp", "").strip()
        email = request.POST.get("support_email", "").strip()
        if rate:
            setting.default_commission_percent = Decimal(rate)
        if phone:
            setting.support_phone = phone
        if whatsapp:
            setting.support_whatsapp = whatsapp
        if email:
            setting.support_email = email
        setting.save()
        log_audit(request.user, "Updated platform settings", "PlatformSetting", setting.id)
        messages.success(request, "Platform settings updated.")
    return redirect("core:admin_dashboard")