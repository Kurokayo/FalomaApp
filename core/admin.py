from django.contrib import admin

from .models import Memory, Schedule

admin.site.register(Schedule)
admin.site.register(Memory)