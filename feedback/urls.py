from django.urls import path
from . import views

app_name = "feedback"

urlpatterns = [
    path("review/<int:booking_id>/", views.submit_review, name="submit_review"),
    path("complaint/<int:booking_id>/", views.submit_complaint, name="submit_complaint"),
    path("complaint/<int:complaint_id>/resolve/", views.resolve_complaint, name="resolve_complaint"),
]
