from django.contrib import admin
from .models import SystemConfig

@admin.register(SystemConfig)
class SystemConfigAdmin(admin.ModelAdmin):
    list_display = ['key', 'description']
    
    # 仅允许 系统管理员 查看
    def has_view_permission(self, request, obj=None):
        return request.user.is_authenticated and request.user.role == "system_admin"
    # 禁止新增
    def has_add_permission(self, request):
        return False
    # 禁止修改
    def has_change_permission(self, request, obj=None):
        return False
    # 禁止删除
    def has_delete_permission(self, request, obj=None):
        return False