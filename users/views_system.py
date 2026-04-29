"""
系统管理员视图 - 完全独立
============================

这层只给system_admin用！绝对隔离。

URL前缀: /system/

核心原则：
1. 绝对不碰任何学校的业务数据
2. 只做系统级别的管理
3. 永远看不到活动、社团、学生这些数据
"""

from django.shortcuts import render, redirect
from django.contrib import messages
from core.permissions import system_admin_only
from school.models import School
from users.models import User


@system_admin_only
def home(request):
    """系统控制台首页"""
    return redirect('system_dashboard')


@system_admin_only
def dashboard(request):
    """
    系统管理员仪表盘
    
    只显示系统级别的统计：
    - 学校总数
    - 用户总数
    - 系统配置状态
    """
    school_count = School.objects.count()
    user_count = User.objects.count()
    
    return render(request, 'system/dashboard.html', {
        'school_count': school_count,
        'user_count': user_count
    })


@system_admin_only
def school_list(request):
    """
    学校列表管理
    
    系统管理员才能增删改查学校
    """
    schools = School.objects.all().order_by('-created_at')
    
    return render(request, 'system/school_list.html', {
        'schools': schools
    })


@system_admin_only
def user_list(request):
    """
    系统管理员查看所有用户
    
    注意：只能看，不能改业务数据
    """
    users = User.objects.all().select_related('school').order_by('-date_joined')
    
    return render(request, 'system/user_list.html', {
        'users': users
    })
