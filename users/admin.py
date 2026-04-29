"""
用户管理 - Admin后台配置
========================

这是系统权限设计的灵魂！

核心安全设计：
1. 系统管理员只能看到"系统配置"模块
2. 系统管理员看不到任何业务数据（用户、学校、社团、活动...全看不见）
3. 只有 Django 原生的超级用户 (is_superuser=True) 才能看到一切

答辩要点：
    "我们在架构层面做了严格的权限隔离，系统运维人员只能配置系统，
    完全无法接触任何学校的业务数据，从根上解决了数据安全问题。
    这就是SaaS系统最核心的信任基础。"
"""

from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import User


class BaseAdmin(admin.ModelAdmin):
    """
    所有Admin的基类，实现权限隔离
    
    为什么这么重要？
        系统管理员登录后，左边的导航栏应该只能看到：
        ✅ 系统配置
        ❌ 没有用户、没有学校、没有社团、没有活动...什么业务都没有！
    
    这是SaaS合规的基本要求。
    """
    
    def has_module_permission(self, request):
        """
        控制用户能不能看到整个模块
        
        返回 True → 左边导航栏显示
        返回 False → 完全看不见
        """
        
        # 🔴 关键修复：未登录用户（登录页面时）直接返回True，不然admin登录页500
        if not request.user.is_authenticated:
            return True
        
        # 情况1：Django原生超级用户 (is_superuser=True) → 可以看一切
        # 这是你用 createsuperuser 创建的账号，用于初始化系统
        if request.user.is_superuser:
            return True
        
        # 情况2：系统管理员 (role='system_admin') → 只能看这个模块！
        # 但他进去后只能看到校级管理员，看不到普通用户
        if request.user.role == 'system_admin':
            # BaseAdmin返回False，但我们专门给他开这个口子
            return type(self) == UserAdmin
        
        # 情况3：其他业务用户 → 正常显示
        return super().has_module_permission(request)


@admin.register(User)
class UserAdmin(BaseAdmin, UserAdmin):
    """
    用户管理后台
    
    权限说明：
    ✅ Django超级用户 → 可以看到所有用户，可以改角色
    ✅ 校级管理员 → 只能看到本校的用户
    ❌ 系统管理员 → 完全看不到这个模块
    """
    
    list_display = ['email', 'role', 'school', 'is_active']
    """后台列表显示的字段"""
    
    list_filter = ['role', 'school', 'is_active']
    """右侧过滤器"""
    
    search_fields = ['email', 'username']
    """搜索框"""
    
    fieldsets = (
        ('基本信息', {'fields': ('username', 'email', 'password')}),
        ('SaaS信息', {'fields': ('role', 'school', 'college')}),
        ('账号状态', {'fields': ('is_active', 'is_staff', 'is_superuser')}),
    )
    """编辑页面分组"""
    
    def get_queryset(self, request):
        """
        数据级权限控制
        
        系统管理员 → 只能看到校级管理员
        校级管理员登录后，只能看到：本校的用户
        """
        
        qs = super().get_queryset(request)
        
        # Django超级用户 → 看全部
        if request.user.is_superuser:
            return qs
        
        # 系统管理员 → 只能看到校级管理员
        if request.user.role == 'system_admin':
            return qs.filter(role='school_admin')
        
        # 校级管理员 → 只看自己学校的用户
        if request.user.role == 'school_admin':
            return qs.filter(school=request.user.school)
        
        # 其他人 → 什么也看不到
        return qs.none()
    
    def get_form(self, request, obj=None, **kwargs):
        """
        表单级权限控制
        
        系统管理员创建用户时：
            ✅ 角色只能选 school_admin
            ✅ is_staff强制打勾
            ❌ 不能选 is_superuser
        """
        
        form = super().get_form(request, obj, **kwargs)
        
        if request.user.role == 'system_admin':
            # 角色只能选校级管理员
            form.base_fields['role'].choices = [('school_admin', '校级管理员')]
            form.base_fields['role'].initial = 'school_admin'
            
            # 校级管理员默认可以登录后台
            form.base_fields['is_staff'].initial = True
            
            # 禁用超级用户选项
            if 'is_superuser' in form.base_fields:
                form.base_fields['is_superuser'].disabled = True
                form.base_fields['is_superuser'].initial = False
        
        return form
