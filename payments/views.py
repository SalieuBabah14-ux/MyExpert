import io
from decimal import Decimal
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect
import openpyxl
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from bookings.models import Booking
from core.utils import log_audit, notify_user
from .models import Payment


@login_required
def record_payment(request, booking_id):
    booking = get_object_or_404(Booking, id=booking_id)
    if request.method == "POST":
        method = request.POST.get("payment_method", Payment.PaymentMethod.CASH)
        ref = request.POST.get("reference_number", "").strip()
        amount_str = request.POST.get("gross_amount_nle", "").strip()
        if amount_str:
            is_admin = request.user.role == "admin" or request.user.is_superuser
            status = Payment.Status.VERIFIED if is_admin else Payment.Status.PENDING
            payment = Payment.objects.create(
                booking=booking,
                payment_method=method,
                reference_number=ref,
                gross_amount_nle=Decimal(amount_str),
                status=status,
                recorded_by=request.user,
            )
            notify_user(
                booking.expert.user,
                f"Payment Recorded ({booking.reference_code})",
                f"Payment of NLe {payment.gross_amount_nle} via {payment.get_payment_method_display()} recorded.",
                f"/bookings/{booking.id}/",
            )
            messages.success(request, f"Payment of NLe {payment.gross_amount_nle} recorded.")
        else:
            messages.error(request, "Please enter a valid payment amount in NLe.")
    return redirect("bookings:detail", booking_id=booking.id)


@login_required
def verify_payment(request, payment_id):
    if request.user.role != "admin" and not request.user.is_superuser:
        return redirect("core:dashboard")
    payment = get_object_or_404(Payment, id=payment_id)
    if request.method == "POST":
        new_status = request.POST.get("status", Payment.Status.VERIFIED)
        if new_status in {Payment.Status.VERIFIED, Payment.Status.REFUNDED}:
            payment.status = new_status
            payment.save(update_fields=["status"])
            log_audit(request.user, f"Payment marked {new_status}", "Payment", payment.id)
            messages.success(request, f"Payment #{payment.id} marked as {payment.get_status_display()}.")
    return redirect("core:admin_dashboard")


@login_required
def export_transactions_excel(request):
    if request.user.role != "admin" and not request.user.is_superuser:
        return redirect("core:dashboard")
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Transactions"
    ws.append([
        "Payment ID",
        "Booking Ref",
        "Customer",
        "Expert",
        "Method",
        "Reference",
        "Gross (NLe)",
        "Commission %",
        "Commission (NLe)",
        "Expert Net (NLe)",
        "Status",
        "Date",
    ])
    for p in Payment.objects.select_related("booking", "booking__customer", "booking__expert").all():
        ws.append([
            p.id,
            p.booking.reference_code,
            p.booking.customer.email,
            p.booking.expert.full_name,
            p.get_payment_method_display(),
            p.reference_number,
            float(p.gross_amount_nle),
            float(p.commission_rate),
            float(p.commission_amount_nle),
            float(p.expert_net_nle),
            p.get_status_display(),
            p.paid_at.strftime("%Y-%m-%d %H:%M"),
        ])
    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    resp = HttpResponse(
        buf.read(),
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )
    resp["Content-Disposition"] = 'attachment; filename="my_expert_transactions.xlsx"'
    return resp


@login_required
def export_transactions_pdf(request):
    if request.user.role != "admin" and not request.user.is_superuser:
        return redirect("core:dashboard")
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    width, height = A4
    y = height - 50
    c.setFont("Helvetica-Bold", 14)
    c.drawString(40, y, "My Expert — Financial & Commission Report (NLe)")
    y -= 25
    c.setFont("Helvetica", 9)
    for p in Payment.objects.select_related("booking", "booking__expert").all():
        line = (
            f"#{p.id} | {p.booking.reference_code} | {p.booking.expert.full_name} | "
            f"{p.get_payment_method_display()} | Gross: NLe {p.gross_amount_nle} | "
            f"Comm: NLe {p.commission_amount_nle} | Net: NLe {p.expert_net_nle} | {p.get_status_display()}"
        )
        c.drawString(40, y, line[:110])
        y -= 16
        if y < 50:
            c.showPage()
            y = height - 50
            c.setFont("Helvetica", 9)
    c.save()
    buf.seek(0)
    resp = HttpResponse(buf.read(), content_type="application/pdf")
    resp["Content-Disposition"] = 'attachment; filename="my_expert_financial_report.pdf"'
    return resp
