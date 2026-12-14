from django.urls import path
from . import views

app_name = "services"

urlpatterns = [
    path("", views.service_directory, name="directory"),
    path("category/<slug:slug>/", views.category_detail, name="category_detail"),
    path("expert/<int:expert_id>/", views.expert_profile_detail, name="expert_detail"),
    path("add/", views.add_service, name="add_service"),
    path("<int:service_id>/toggle/", views.toggle_service_active, name="toggle_service"),
]
