from django.contrib import admin
from .models import CustomerProfile, ExpertDocument, ExpertProfile, User

admin.site.register(User)
admin.site.register(CustomerProfile)
admin.site.register(ExpertProfile)
admin.site.register(ExpertDocument)
