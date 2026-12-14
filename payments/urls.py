from django.urls import path
from . import views

app_name = "payments"

urlpatterns = [
    path("record/<int:booking_id>/", views.record_payment, name="record_payment"),
    path("verify/<int:payment_id>/", views.verify_payment, name="verify_payment"),
    path("export/excel/", views.export_transactions_excel, name="export_excel"),
    path("export/pdf/", views.export_transactions_pdf, name="export_pdf"),
]
