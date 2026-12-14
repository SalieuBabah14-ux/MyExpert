from django.contrib import admin
from .models import Complaint, Review

admin.site.register(Review)
admin.site.register(Complaint)
