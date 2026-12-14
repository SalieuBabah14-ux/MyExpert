from django.urls import path
from . import views

app_name = "bookings"

urlpatterns = [
    path("create/<int:expert_id>/", views.create_booking, name="create"),
    path("<int:booking_id>/", views.booking_detail, name="detail"),
    path("<int:booking_id>/status/", views.update_booking_status, name="update_status"),
    path("<int:booking_id>/quote/create/", views.create_quotation, name="create_quotation"),
    path("quote/<int:quote_id>/respond/", views.respond_quotation, name="respond_quotation"),
    path("<int:booking_id>/message/", views.post_booking_message, name="post_message"),
]
