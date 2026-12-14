from django.contrib import admin
from .models import AuditLog, Location, Notification, PlatformSetting

admin.site.register(Location)
admin.site.register(PlatformSetting)
admin.site.register(Notification)
admin.site.register(AuditLog)
