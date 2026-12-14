from django.contrib import admin
from .models import Category, ExpertService, ServiceImage, SolutionKeyword

admin.site.register(Category)
admin.site.register(SolutionKeyword)
admin.site.register(ExpertService)
admin.site.register(ServiceImage)
