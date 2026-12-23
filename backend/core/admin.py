from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import (
    Application,
    ApplicationStatusEvent,
    Company,
    Interview,
    Job,
    Notification,
    Placement,
    StudentProfile,
    User,
)

admin.site.register(User, UserAdmin)
admin.site.register(StudentProfile)
admin.site.register(Company)
admin.site.register(Job)
admin.site.register(Application)
admin.site.register(Placement)
admin.site.register(ApplicationStatusEvent)
admin.site.register(Interview)
admin.site.register(Notification)
