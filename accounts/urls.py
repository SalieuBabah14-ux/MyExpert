from django.urls import path
from . import views

app_name = "accounts"

urlpatterns = [
    path("login/", views.login_view, name="login"),
    path("logout/", views.logout_view, name="logout"),
    path("register/customer/", views.register_customer, name="register_customer"),
    path("register/expert/", views.register_expert, name="register_expert"),
    path("customer/dashboard/", views.customer_dashboard, name="customer_dashboard"),
    path("expert/dashboard/", views.expert_dashboard, name="expert_dashboard"),
    path("expert/upload-document/", views.upload_expert_document, name="upload_expert_document"),
]
