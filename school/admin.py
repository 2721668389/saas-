"""
学校管理 - Admin后台
======================

权限设计（最精妙的地方）：
✅ 系统管理员 → 可以管理学校列表
✅ 系统管理员 → 可以创建学校
✅ 校级管理员 → 看不到这个模块！
❌ 任何人都不能在Admin里删学校（合规要求）
"""

from django.contrib import admin
from .models import School, College


@admin.register(School)
class SchoolAdmin(admin.ModelAdmin):
    list_display = ['name', 'code', 'is_allow_statistics']
    search_fields = ['name', 'code']
    
    def has_module_permission(self, request):
        """只有系统管理员能看到这个模块"""
        if not request.user.is_authenticated:
            return True
        return request.user.role == 'system_admin' or request.user.is_superuser
    
    def has_view_permission(self, request, obj=None):
        return self.has_module_permission(request)
    
    def has_add_permission(self, request):
        return self.has_module_permission(request)
    
    def has_change_permission(self, request, obj=None):
        return self.has_module_permission(request)
    
    def has_delete_permission(self, request, obj=None):
        """学校不能删除！只能禁用"""
        return False


@admin.register(College)
class CollegeAdmin(admin.ModelAdmin):
    list_display = ['name', 'school', 'code']
    list_filter = ['school']
    search_fields = ['name']
    
    def has_module_permission(self, request):
        if not request.user.is_authenticated:
            return True
        # 系统管理员和校级管理员都能看
        return request.user.role in ['system_admin', 'school_admin'] or request.user.is_superuser
    
    def get_queryset(self, request):
        qs = super().get_queryset(request)
        
        # 校级管理员只看自己学校的学院
        if request.user.role == 'school_admin':
            return qs.filter(school=request.user.school)
        
        return qs
