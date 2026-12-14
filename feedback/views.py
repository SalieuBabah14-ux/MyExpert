from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect
from accounts.models import User
from bookings.models import Booking
from core.utils import log_audit, notify_user
from .models import Complaint, Review


@login_required
def submit_review(request, booking_id):
    booking = get_object_or_404(Booking, id=booking_id, customer=request.user)
    if booking.status != Booking.Status.COMPLETED:
        messages.error(request, "Reviews can only be submitted after a job is completed.")
        return redirect("bookings:detail", booking_id=booking.id)
    if request.method == "POST":
        rating = int(request.POST.get("rating", 5))
        comment = request.POST.get("comment", "").strip()
        Review.objects.update_or_create(
            booking=booking,
            defaults={
                "customer": request.user,
                "expert": booking.expert,
                "rating": max(1, min(5, rating)),
                "comment": comment,
            },
        )
        notify_user(
            booking.expert.user,
            f"New {rating}-Star Review ({booking.reference_code})",
            comment or "A customer rated your completed service.",
            f"/services/expert/{booking.expert.id}/",
        )
        messages.success(request, "Thank you! Your review has been published.")
    return redirect("bookings:detail", booking_id=booking.id)


@login_required
def submit_complaint(request, booking_id):
    booking = get_object_or_404(Booking, id=booking_id)
    if request.method == "POST":
        subject = request.POST.get("subject", "").strip()
        description = request.POST.get("description", "").strip()
        if subject and description:
            Complaint.objects.create(
                booking=booking,
                raised_by=request.user,
                subject=subject,
                description=description,
            )
            for admin_user in User.objects.filter(role=User.Role.ADMIN, is_active=True):
                notify_user(
                    admin_user,
                    f"New Complaint on {booking.reference_code}",
                    subject,
                    "/admin-console/",
                )
            messages.warning(request, "Complaint submitted to platform administrators.")
        else:
            messages.error(request, "Please enter a subject and description for your complaint.")
    return redirect("bookings:detail", booking_id=booking.id)


@login_required
def resolve_complaint(request, complaint_id):
    if request.user.role != "admin" and not request.user.is_superuser:
        return redirect("core:dashboard")
    complaint = get_object_or_404(Complaint, id=complaint_id)
    if request.method == "POST":
        complaint.status = request.POST.get("status", Complaint.Status.RESOLVED)
        complaint.resolution_note = request.POST.get("resolution_note", "").strip()
        complaint.save(update_fields=["status", "resolution_note"])
        notify_user(
            complaint.raised_by,
            f"Complaint Update ({complaint.booking.reference_code})",
            f"Status: {complaint.get_status_display()}. {complaint.resolution_note}",
            f"/bookings/{complaint.booking.id}/",
        )
        log_audit(request.user, f"Complaint #{complaint.id} -> {complaint.status}", "Complaint", complaint.id)
        messages.success(request, "Complaint updated.")
    return redirect("core:admin_dashboard")
