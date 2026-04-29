from django.contrib import admin
from .models import Recruitment, Application

class BaseAdmin(admin.ModelAdmin):
    def has_module_permission(self, request):
        if not request.user.is_authenticated:
            return False
        if request.user.role == "system_admin":
            return False
        return True

    def has_view_permission(self, request, obj=None):
        return self.has_module_permission(request)

@admin.register(Recruitment)
class RecruitmentAdmin(BaseAdmin):
    list_display = ['title', 'total_sign_up', 'total_admitted']

@admin.register(Application)
class ApplicationAdmin(BaseAdmin):
    pass