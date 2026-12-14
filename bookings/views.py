from decimal import Decimal
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.shortcuts import get_object_or_404, redirect, render
from accounts.models import ExpertProfile
from core.models import Location
from core.utils import notify_user
from payments.models import Payment
from services.models import Category, ExpertService
from .models import Booking, BookingAttachment, BookingMessage, Quotation


@login_required
def create_booking(request, expert_id):
    expert = get_object_or_404(ExpertProfile, id=expert_id)
    categories = Category.objects.filter(is_active=True)
    locations = Location.objects.filter(is_active=True)
    services = ExpertService.objects.filter(expert=expert, is_active=True)

    if request.method == "POST":
        category_id = request.POST.get("category")
        service_id = request.POST.get("service")
        location_id = request.POST.get("location")
        problem_title = request.POST.get("problem_title", "").strip()
        problem_description = request.POST.get("problem_description", "").strip()
        street_address = request.POST.get("street_address", "").strip()
        preferred_date = request.POST.get("preferred_date")
        preferred_time = request.POST.get("preferred_time") or None
        budget = request.POST.get("estimated_budget_nle") or None

        if category_id and location_id and problem_title and problem_description and street_address and preferred_date:
            booking = Booking.objects.create(
                customer=request.user,
                expert=expert,
                category=get_object_or_404(Category, id=category_id),
                service=ExpertService.objects.filter(id=service_id).first() if service_id else None,
                location=get_object_or_404(Location, id=location_id),
                problem_title=problem_title,
                problem_description=problem_description,
                street_address=street_address,
                preferred_date=preferred_date,
                preferred_time=preferred_time,
                estimated_budget_nle=budget,
            )
            for uploaded in request.FILES.getlist("attachments"):
                BookingAttachment.objects.create(
                    booking=booking, file=uploaded, uploaded_by=request.user
                )
            notify_user(
                expert.user,
                f"New Service Request ({booking.reference_code})",
                f"{request.user.email} requested: {booking.problem_title}",
                f"/bookings/{booking.id}/",
            )
            messages.success(request, f"Service request {booking.reference_code} submitted!")
            return redirect("bookings:detail", booking_id=booking.id)
        messages.error(request, "Please fill in all required booking fields.")

    return render(
        request,
        "customer/create_booking.html",
        {
            "expert": expert,
            "categories": categories,
            "locations": locations,
            "services": services,
        },
    )


@login_required
def booking_detail(request, booking_id):
    booking = get_object_or_404(
        Booking.objects.select_related("customer", "expert", "expert__user", "category", "location"),
        id=booking_id,
    )
    is_customer = booking.customer == request.user
    is_expert = booking.expert.user == request.user
    is_admin = request.user.role == "admin" or request.user.is_superuser
    if not (is_customer or is_expert or is_admin):
        messages.error(request, "You do not have permission to view this booking.")
        return redirect("core:dashboard")

    history = booking.status_history.select_related("changed_by").all()
    quotations = booking.quotations.all()
    payments = booking.payments.all()
    thread_messages = booking.messages.select_related("sender").all()
    attachments = booking.attachments.all()
    has_review = hasattr(booking, "review")

    return render(
        request,
        "customer/booking_detail.html",
        {
            "booking": booking,
            "history": history,
            "quotations": quotations,
            "payments": payments,
            "thread_messages": thread_messages,
            "attachments": attachments,
            "next_statuses": booking.available_next_statuses(),
            "payment_methods": Payment.PaymentMethod.choices,
            "is_customer": is_customer,
            "is_expert": is_expert,
            "is_admin": is_admin,
            "has_review": has_review,
        },
    )


@login_required
def update_booking_status(request, booking_id):
    booking = get_object_or_404(Booking, id=booking_id)
    if request.method == "POST":
        new_status = request.POST.get("new_status")
        note = request.POST.get("note", "").strip()
        try:
            booking.transition_to(new_status=new_status, changed_by=request.user, note=note)
            recipient = booking.customer if request.user == booking.expert.user else booking.expert.user
            notify_user(
                recipient,
                f"Booking {booking.reference_code} Updated",
                f"Status is now {booking.get_status_display()}.",
                f"/bookings/{booking.id}/",
            )
            messages.success(request, f"Booking status updated to {booking.get_status_display()}.")
        except ValidationError as exc:
            messages.error(request, str(exc))
    return redirect("bookings:detail", booking_id=booking.id)


@login_required
def create_quotation(request, booking_id):
    booking = get_object_or_404(Booking, id=booking_id)
    if booking.expert.user != request.user:
        messages.error(request, "Only the assigned expert can submit a quotation.")
        return redirect("bookings:detail", booking_id=booking.id)

    if request.method == "POST":
        work_summary = request.POST.get("work_summary", "").strip()
        labour = Decimal(request.POST.get("labour_cost_nle") or "0")
        material = Decimal(request.POST.get("material_cost_nle") or "0")
        additional = Decimal(request.POST.get("additional_cost_nle") or "0")
        duration = request.POST.get("estimated_duration", "").strip()
        valid_until = request.POST.get("valid_until")

        if work_summary and duration and valid_until:
            quote = Quotation.objects.create(
                booking=booking,
                work_summary=work_summary,
                labour_cost_nle=labour,
                material_cost_nle=material,
                additional_cost_nle=additional,
                estimated_duration=duration,
                valid_until=valid_until,
            )
            if booking.status == Booking.Status.PENDING:
                booking.transition_to(Booking.Status.QUOTED, request.user, f"Quotation NLe {quote.total_amount_nle} sent")
            notify_user(
                booking.customer,
                f"New Quotation for {booking.reference_code}",
                f"Expert submitted a quote of NLe {quote.total_amount_nle}.",
                f"/bookings/{booking.id}/",
            )
            messages.success(request, f"Quotation of NLe {quote.total_amount_nle} sent to customer.")
        else:
            messages.error(request, "Please fill in all quotation fields.")
    return redirect("bookings:detail", booking_id=booking.id)


@login_required
def respond_quotation(request, quote_id):
    quote = get_object_or_404(Quotation.objects.select_related("booking"), id=quote_id)
    booking = quote.booking
    if booking.customer != request.user:
        messages.error(request, "Only the customer can respond to a quotation.")
        return redirect("bookings:detail", booking_id=booking.id)

    if request.method == "POST":
        decision = request.POST.get("decision")
        if decision == "accept":
            quote.status = Quotation.QuoteStatus.ACCEPTED
            quote.save(update_fields=["status"])
            booking.agreed_amount_nle = quote.total_amount_nle
            booking.save(update_fields=["agreed_amount_nle"])
            if booking.status in {Booking.Status.QUOTED, Booking.Status.ACCEPTED}:
                booking.transition_to(Booking.Status.CONFIRMED, request.user, f"Accepted quote #{quote.id}")
            notify_user(
                booking.expert.user,
                f"Quotation Accepted ({booking.reference_code})",
                f"Customer accepted your quote of NLe {quote.total_amount_nle}.",
                f"/bookings/{booking.id}/",
            )
            messages.success(request, "Quotation accepted and booking confirmed!")
        elif decision == "decline":
            quote.status = Quotation.QuoteStatus.DECLINED
            quote.save(update_fields=["status"])
            notify_user(
                booking.expert.user,
                f"Quotation Declined ({booking.reference_code})",
                "Customer declined the quotation.",
                f"/bookings/{booking.id}/",
            )
            messages.info(request, "Quotation declined.")
    return redirect("bookings:detail", booking_id=booking.id)


@login_required
def post_booking_message(request, booking_id):
    booking = get_object_or_404(Booking, id=booking_id)
    if request.method == "POST":
        body = request.POST.get("body", "").strip()
        if body:
            BookingMessage.objects.create(booking=booking, sender=request.user, body=body)
            recipient = booking.customer if request.user == booking.expert.user else booking.expert.user
            notify_user(
                recipient,
                f"New Message on {booking.reference_code}",
                body[:120],
                f"/bookings/{booking.id}/",
            )
    return redirect("bookings:detail", booking_id=booking.id)
