from django.urls import path
from . import views

app_name = "core"

urlpatterns = [
    path("", views.home, name="home"),
    path("find-a-solution/", views.find_a_solution, name="find_a_solution"),
    path("how-it-works/", views.how_it_works, name="how_it_works"),
    path("about/", views.about, name="about"),
    path("contact/", views.contact, name="contact"),
    path("faq/", views.faq, name="faq"),
    path("notifications/", views.notifications_list, name="notifications"),
    path("notifications/<int:notif_id>/read/", views.mark_notification_read, name="mark_notification_read"),
    path("dashboard/", views.role_dashboard_redirect, name="dashboard"),
    path("admin-console/", views.admin_dashboard, name="admin_dashboard"),
    path("admin-console/verify-expert/<int:expert_id>/", views.admin_verify_expert, name="admin_verify_expert"),
    path("admin-console/toggle-user/<int:user_id>/", views.admin_toggle_user, name="admin_toggle_user"),
    path("admin-console/settings/", views.admin_update_settings, name="admin_update_settings"),
]
