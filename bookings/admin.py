from django.contrib import admin
from .models import Booking, BookingAttachment, BookingMessage, BookingStatusHistory, Quotation

admin.site.register(Booking)
admin.site.register(BookingAttachment)
admin.site.register(Quotation)
admin.site.register(BookingMessage)
admin.site.register(BookingStatusHistory)
