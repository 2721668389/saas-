"""
SaaS角色权限体系 - 核心基础设施
================================

本文件实现了整个系统的权限控制核心，所有视图都应该使用这里的装饰器。

设计原则：
1. 系统管理员永远禁止访问业务数据
2. 高角色自动继承低角色的权限
3. 用数字层级简化权限判断（数字大 = 权限高）
4. 一处写好，处处复用，杜绝重复代码

使用方法：
    from core.permissions import role_required, level_required

    @role_required(['director', 'president'])
    def my_view(request):
        # 只有部长、社长、以及更高角色能访问
        # 系统管理员会被自动拦截到控制台
        ...

    @level_required(2)
    def important_view(request):
        # 权限等级>=2才能访问（社长=2，院长=3，校长=4）
        ...
"""

from functools import wraps
from django.shortcuts import redirect
from django.http import HttpResponseForbidden


# ==============================================
# 角色数字层级定义（答辩/开发时看这个就清楚了）
# 数字越大 = 权限越高
# ==============================================
ROLE_LEVEL = {
    'system_admin': 999,       # 系统管理员 - 特殊，单独拦截，不参与业务
    'school_admin': 4,         # 校级管理员 - 第4级审批
    'college_admin': 3,        # 院级管理员 - 第3级审批
    'president': 2,            # 社长 - 第2级审批
    'vice_president': 2,       # 副社长 - 同社长级别
    'director': 1,             # 部长 - 第1级审批（初审）
    'vice_director': 1,        # 副部长 - 同部长级别
    'teacher': 1,              # 指导老师 - 同部长级别
    'member': 0,               # 普通社员
    'student': 0,              # 普通学生
}


# ==============================================
# 角色继承关系表
# 高权限角色自动拥有低权限角色的所有权限
# ==============================================
ROLE_HIERARCHY = {
    # 校级管理员可以做所有下面角色能做的事
    'school_admin': ['school_admin', 'college_admin', 'president', 'vice_president', 
                     'director', 'vice_director', 'teacher', 'member', 'student'],
    # 院级管理员可以做院及以下的事
    'college_admin': ['college_admin', 'president', 'vice_president', 'director', 
                      'vice_director', 'teacher', 'member', 'student'],
    # 社长可以做社长及以下的事
    'president': ['president', 'vice_president', 'director', 'vice_director', 
                  'teacher', 'member', 'student'],
    # 部长可以做部长和部员的事
    'director': ['director', 'vice_director', 'member', 'student'],
}


# ==============================================
# 【核心装饰器1】按角色名称控制权限
# ==============================================
def role_required(allowed_roles):
    """
    按角色名称控制访问权限
    
    参数：
        allowed_roles: 列表或字符串，如 ['president', 'director'] 或 'school_admin'
        
    自动特性：
        1. 未登录用户 → 跳转到登录页
        2. 系统管理员 → 自动跳转到系统控制台（禁止看业务）
        3. 高权限角色 → 自动继承低权限角色（校长可以访问部长的页面）
    """
    def decorator(view_func):
        @wraps(view_func)
        def _wrapped_view(request, *args, **kwargs):
            # 1. 未登录 → 去登录
            if not request.user.is_authenticated:
                return redirect('login')
            
            user_role = request.user.role
            
            # 2. 系统管理员 → 禁止访问任何业务页面，直接去系统控制台
            if user_role == 'system_admin':
                return redirect('system_dashboard')
            
            # 3. 支持传单个字符串的写法，统一转成列表
            if isinstance(allowed_roles, str):
                allowed = [allowed_roles]
            else:
                allowed = allowed_roles
            
            # 4. 精确匹配：如果角色在允许列表里，直接过
            if user_role in allowed:
                return view_func(request, *args, **kwargs)
            
            # 5. 权限继承：如果高角色包含低角色权限，也可以过
            # 例：允许 'director'，那 'president' 也应该能访问
            for role in allowed:
                if user_role in ROLE_HIERARCHY and role in ROLE_HIERARCHY[user_role]:
                    return view_func(request, *args, **kwargs)
            
            # 6. 以上都不满足 → 权限不足
            return HttpResponseForbidden("❌ 权限不足，请联系管理员升级您的角色")
        return _wrapped_view
    return decorator


# ==============================================
# 【核心装饰器3】只有系统管理员才能访问
# ==============================================
def system_admin_only(view_func):
    """
    系统管理员专属装饰器
    
    这是系统最高权限！
    
    核心安全设计：
    1. 只有 system_admin 角色能访问
    2. 其他所有角色（包括校级管理员）都不能访问
    3. 从架构上确保系统和业务完全隔离
    """
    @wraps(view_func)
    def _wrapped_view(request, *args, **kwargs):
        # 1. 未登录 → 去登录
        if not request.user.is_authenticated:
            return redirect('login')
        
        # 2. 必须是系统管理员
        if request.user.role != 'system_admin':
            return HttpResponseForbidden("❌ 只有系统管理员才能访问此页面")
        
        # 3. 系统管理员永远不绑定学校（重要的安全设计）
        if hasattr(request, 'school'):
            delattr(request, 'school')
        
        return view_func(request, *args, **kwargs)
    return _wrapped_view



# ==============================================
# 【核心装饰器2】按角色等级控制权限
# ==============================================
def level_required(min_level):
    """
    按权限等级数字控制访问权限（审批流最常用）
    
    参数：
        min_level: 最低权限等级
            1 = 部长及以上
            2 = 社长及以上
            3 = 院级管理员及以上
            4 = 校级管理员及以上
        
    例子：
        @level_required(4)  # 只有校级管理员能审批的活动
        def activity_school_approve(request):
            ...
    """
    def decorator(view_func):
        @wraps(view_func)
        def _wrapped_view(request, *args, **kwargs):
            # 1. 未登录 → 去登录
            if not request.user.is_authenticated:
                return redirect('login')
            
            # 2. 获取用户的权限等级数字
            user_level = ROLE_LEVEL.get(request.user.role, 0)
            
            # 3. 系统管理员 → 禁止访问业务页面
            if request.user.role == 'system_admin':
                return redirect('system_dashboard')
            
            # 4. 数字比较，简单直接
            if user_level >= min_level:
                return view_func(request, *args, **kwargs)
            
            return HttpResponseForbidden(
                f"❌ 权限不足！需要至少 {min_level} 级权限，"
                f"您当前是 {user_level} 级"
            )
        return _wrapped_view
    return decorator


# ==============================================
# 【快捷装饰器】只允许校级管理员访问
# ==============================================
def school_admin_only(view_func):
    """
    只允许校级管理员访问的快捷装饰器
    用于全校级别的报表、配置等敏感操作
    """
    @wraps(view_func)
    def _wrapped_view(request, *args, **kwargs):
        # 1. 未登录 → 去登录
        if not request.user.is_authenticated:
            return redirect('login')
        
        # 2. 系统管理员 → 禁止访问业务页面
        if request.user.role == 'system_admin':
            return redirect('system_dashboard')
        
        # 3. 精确判断只能是校级管理员
        if request.user.role != 'school_admin':
            return HttpResponseForbidden("❌ 仅校级管理员可以访问此页面")
        
        return view_func(request, *args, **kwargs)
    return _wrapped_view
