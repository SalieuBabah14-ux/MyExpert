from .models import Notification, PlatformSetting


def platform_globals(request):
    settings_obj = PlatformSetting.objects.first() or PlatformSetting()
    unread_count = 0
    if getattr(request, "user", None) and request.user.is_authenticated:
        unread_count = Notification.objects.filter(user=request.user, is_read=False).count()
    return {
        "brand_name": settings_obj.brand_name,
        "brand_tagline": settings_obj.tagline,
        "currency_code": settings_obj.currency_code,
        "support_phone": settings_obj.support_phone,
        "support_whatsapp": settings_obj.support_whatsapp,
        "support_email": settings_obj.support_email,
        "unread_notifications_count": unread_count,
    }
