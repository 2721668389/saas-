"""
社团管理 - Admin后台
====================

精细化权限设计：

✅ 校级管理员：
    → 看到全校所有社团

✅ 院级管理员：
    → 只能看到自己学院的社团
    → 创建社团时只能选自己的学院

✅ 社长/部长：
    → 只能看到自己所在的社团
"""

from django.contrib import admin
from .models import Org, Department, Member


class BaseAdmin(admin.ModelAdmin):
    def has_module_permission(self, request):
        if not request.user.is_authenticated:
            return True
        # 系统管理员不能看
        if request.user.role == "system_admin":
            return False
        return True

    def has_view_permission(self, request, obj=None):
        return self.has_module_permission(request)


@admin.register(Org)
class OrgAdmin(BaseAdmin):
    list_display = ['name', 'college', 'category', 'member_count']
    list_filter = ['college', 'category']
    search_fields = ['name']

    def get_queryset(self, request):
        qs = super().get_queryset(request)

        # Django超级用户 → 看全部
        if request.user.is_superuser:
            return qs

        # 校级管理员 → 看本校所有社团
        if request.user.role == 'school_admin':
            return qs.filter(school=request.user.school)

        # 院级管理员 → 只看自己学院的社团
        if request.user.role == 'college_admin':
            return qs.filter(college=request.user.college)

        # 社长/部长 → 只看自己的社团
        if request.user.role in ['president', 'director']:
            return qs.filter(pk=request.user.org_id) if hasattr(request.user, 'org_id') else qs.none()

        # 其他人 → 什么也看不到
        return qs.none()

    def get_form(self, request, obj=None, **kwargs):
        form = super().get_form(request, obj, **kwargs)

        # 院级管理员创建社团时，学院只能选自己的学院
        if request.user.role == 'college_admin':
            form.base_fields['college'].choices = [
                (request.user.college_id, request.user.college.name)
            ]
            form.base_fields['college'].initial = request.user.college_id
            form.base_fields['college'].disabled = True

        return form

    def member_count(self, obj):
        return obj.members.count()
    member_count.short_description = '人数'


@admin.register(Department)
class DepartmentAdmin(BaseAdmin):
    list_display = ['name', 'org', 'director']

    def get_queryset(self, request):
        qs = super().get_queryset(request)

        if request.user.is_superuser:
            return qs

        if request.user.role == 'school_admin':
            return qs.filter(school=request.user.school)

        if request.user.role == 'college_admin':
            return qs.filter(org__college=request.user.college)

        if request.user.role in ['president', 'director']:
            return qs.filter(org__pk=request.user.org_id) if hasattr(request.user, 'org_id') else qs.none()

        return qs.none()


@admin.register(Member)
class MemberAdmin(BaseAdmin):
    list_display = ['user', 'org', 'position', 'join_date']
    list_filter = ['position']

    def get_queryset(self, request):
        qs = super().get_queryset(request)

        if request.user.is_superuser:
            return qs

        if request.user.role == 'school_admin':
            return qs.filter(school=request.user.school)

        if request.user.role == 'college_admin':
            return qs.filter(org__college=request.user.college)

        if request.user.role in ['president', 'director']:
            return qs.filter(org__pk=request.user.org_id) if hasattr(request.user, 'org_id') else qs.none()

        return qs.none()
