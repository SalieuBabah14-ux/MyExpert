from .models import AuditLog, Notification


def notify_user(user, title: str, message: str, link_url: str = ""):
    if user:
        Notification.objects.create(
            user=user, title=title, message=message, link_url=link_url
        )


def log_audit(actor, action: str, target_model: str = "", target_id: str = "", details: str = ""):
    AuditLog.objects.create(
        actor=actor,
        action=action,
        target_model=target_model,
        target_id=str(target_id),
        details=details,
    )
