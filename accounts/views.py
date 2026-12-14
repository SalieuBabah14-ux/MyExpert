from decimal import Decimal
from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.db.models import Sum
from django.shortcuts import get_object_or_404, redirect, render
from bookings.models import Booking
from core.utils import notify_user
from payments.models import Payment
from services.models import ExpertService
from .forms import CustomerRegisterForm, EmailLoginForm, ExpertRegisterForm
from .models import ExpertDocument, ExpertProfile, User


def login_view(request):
    if request.user.is_authenticated:
        return redirect("core:dashboard")
    form = EmailLoginForm(request, data=request.POST or None)
    if request.method == "POST" and form.is_valid():
        login(request, form.get_user())
        messages.success(request, "Welcome back to My Expert!")
        return redirect("core:dashboard")
    return render(request, "public/login.html", {"form": form})


def logout_view(request):
    logout(request)
    messages.info(request, "You have been signed out.")
    return redirect("core:home")


def register_customer(request):
    form = CustomerRegisterForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        login(request, user)
        messages.success(request, "Your customer account is ready.")
        return redirect("accounts:customer_dashboard")
    return render(request, "public/register_customer.html", {"form": form})


def register_expert(request):
    form = ExpertRegisterForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        login(request, user)
        for admin_user in User.objects.filter(role=User.Role.ADMIN, is_active=True):
            notify_user(
                admin_user,
                "New Expert Registration",
                f"{user.expert_profile.full_name} registered and awaits verification.",
                "/admin-console/",
            )
        messages.success(request, "Expert profile created! Upload your ID/certificates to complete verification.")
        return redirect("accounts:expert_dashboard")
    return render(request, "public/register_expert.html", {"form": form})


@login_required
def customer_dashboard(request):
    bookings = Booking.objects.select_related("expert", "category", "location").filter(
        customer=request.user
    ).order_by("-created_at")
    payments = Payment.objects.select_related("booking", "booking__expert").filter(
        booking__customer=request.user
    ).order_by("-paid_at")
    return render(
        request,
        "customer/dashboard.html",
        {
            "bookings": bookings,
            "payments": payments,
            "completed_count": bookings.filter(status=Booking.Status.COMPLETED).count(),
            "pending_count": bookings.filter(status__in=[Booking.Status.PENDING, Booking.Status.QUOTED, Booking.Status.CONFIRMED, Booking.Status.IN_PROGRESS]).count(),
        },
    )


@login_required
def expert_dashboard(request):
    expert_profile = get_object_or_404(ExpertProfile, user=request.user)
    bookings = Booking.objects.select_related("customer", "category", "location").filter(
        expert=expert_profile
    ).order_by("-created_at")
    services = ExpertService.objects.select_related("category").filter(expert=expert_profile)
    documents = expert_profile.documents.all().order_by("-uploaded_at")
    payments = Payment.objects.select_related("booking").filter(booking__expert=expert_profile).order_by("-paid_at")
    verified_payments = payments.filter(status=Payment.Status.VERIFIED)
    earnings = {
        "gross_nle": verified_payments.aggregate(t=Sum("gross_amount_nle"))["t"] or Decimal("0.00"),
        "commission_nle": verified_payments.aggregate(t=Sum("commission_amount_nle"))["t"] or Decimal("0.00"),
        "net_nle": verified_payments.aggregate(t=Sum("expert_net_nle"))["t"] or Decimal("0.00"),
    }
    return render(
        request,
        "expert/dashboard.html",
        {
            "expert_profile": expert_profile,
            "bookings": bookings,
            "services": services,
            "documents": documents,
            "payments": payments,
            "earnings": earnings,
            "doc_types": ExpertDocument.DocType.choices,
        },
    )


@login_required
def upload_expert_document(request):
    expert_profile = get_object_or_404(ExpertProfile, user=request.user)
    if request.method == "POST" and request.FILES.get("doc_file"):
        doc_type = request.POST.get("doc_type", ExpertDocument.DocType.NATIONAL_ID)
        ExpertDocument.objects.create(
            expert=expert_profile,
            doc_type=doc_type,
            file=request.FILES["doc_file"],
        )
        messages.success(request, "Verification document uploaded for administrator review.")
    else:
        messages.error(request, "Please choose a file to upload.")
    return redirect("accounts:expert_dashboard")
