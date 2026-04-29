"""
活动管理 - Admin后台
======================

审批流在Admin里也可以操作
"""

from django.contrib import admin
from .models import Activity, ApprovalRecord
from users.admin import BaseAdmin


@admin.register(Activity)
class ActivityAdmin(BaseAdmin):
    list_display = ['title', 'level', 'status', 'current_approver_level', 'max_join', 'org']
    list_filter = ['level', 'status', 'org']
    search_fields = ['title']
    readonly_fields = ['submitter', 'current_approver_level']
    
    def get_queryset(self, request):
        qs = super().get_queryset(request)
        
        if request.user.is_superuser:
            return qs
        
        # 校级管理员 → 看本校所有活动
        if request.user.role == 'school_admin':
            return qs.filter(school=request.user.school)
        
        # 院级管理员 → 只看自己学院社团的活动
        if request.user.role == 'college_admin':
            return qs.filter(org__college=request.user.college)
        
        # 社长/部长 → 只看自己社团的活动
        if request.user.role in ['president', 'director']:
            return qs.filter(org__pk=request.user.org_id) if hasattr(request.user, 'org_id') else qs.none()
        
        return qs.none()
    
    def save_model(self, request, obj, form, change):
        if not obj.school_id and request.user.school_id:
            obj.school = request.user.school
        super().save_model(request, obj, form, change)


@admin.register(ApprovalRecord)
class ApprovalRecordAdmin(BaseAdmin):
    """
    审批历史记录
    
    只能看，不能改。审计日志的核心
    """
    list_display = ['activity', 'approver', 'action', 'created_at']
    list_filter = ['action', 'created_at']
    readonly_fields = ['activity', 'approver', 'action', 'comment', 'created_at']
    
    def has_add_permission(self, request):
        return False
    
    def has_change_permission(self, request, obj=None):
        return False
    
    def has_delete_permission(self, request, obj=None):
        return False
