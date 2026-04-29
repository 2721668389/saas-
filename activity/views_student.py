"""
普通学生端视图 - 完全独立
============================

这层只给普通学生用！和管理后台彻底分离。

URL前缀: /student/

所有视图都只做一件事：让学生看活动、报名。
绝对不出现任何审批、管理相关代码！

优点：
1. 代码分离，不会乱
2. 以后加学生功能只改这个文件
3. 权限清晰，永远不会越权
"""

from django.shortcuts import render, redirect, get_object_or_404
from django.http import JsonResponse
from django.contrib import messages
from .models import Activity, ActivityRegistration


def activity_list(request):
    """
    学生端 - 活动大厅
    
    🎯 个性化推荐专区
    基于用户爱好 + 参加历史 = 智能推荐
    """
    if not hasattr(request, 'school') or request.school is None:
        messages.error(request, "请先完善用户信息")
        return redirect('home')
    
    activities = Activity.objects.filter(
        school=request.school,
        status='approved'
    ).order_by('-start_time')
    
    recommended_activities = []
    recommended_orgs = []
    
    if request.user.is_authenticated:
        for activity in activities:
            activity.user_joined = activity.is_user_joined(request.user)
        
        from core.recommender import ActivityRecommender
        rec = ActivityRecommender(request.user)
        
        # 🎯 关键修复：只有用户真的有爱好 或 有参加历史，才推荐
        # 否则不显示推荐区，避免乱推荐
        if rec.has_user_preferences():
            recommended_activities = rec.recommend_activities(limit=6)
            recommended_orgs = rec.recommend_orgs(limit=3)
    
    return render(request, 'student/activity_list.html', {
        'activities': activities,
        'recommended_activities': recommended_activities,
        'recommended_orgs': recommended_orgs
    })


def activity_detail(request, pk):
    """
    学生端 - 活动详情页
    """
    activity = get_object_or_404(
        Activity,
        pk=pk,
        school=request.school,
        status='approved'
    )
    
    user_joined = activity.is_user_joined(request.user) if request.user.is_authenticated else False
    
    return render(request, 'student/activity_detail.html', {
        'activity': activity,
        'user_joined': user_joined,
        'joined_count': activity.joined_count()
    })


def activity_join(request, pk):
    """
    学生端 - 报名活动
    
    ✅ 后端权限校验：老师不参加学生活动！
    """
    if not request.user.is_authenticated:
        messages.error(request, "请先登录")
        return redirect('login')
    
    if request.user.role in ['college_admin', 'school_admin', 'teacher']:
        messages.error(request, '指导老师身份，不需要报名参加学生活动')
        return redirect('console_home')
    
    activity = get_object_or_404(
        Activity,
        pk=pk,
        school=request.school,
        status='approved'
    )
    
    if activity.is_user_joined(request.user):
        messages.warning(request, "您已经报名过这个活动了")
        return redirect('student_activity_detail', pk=pk)
    
    if activity.joined_count() >= activity.max_join:
        messages.error(request, "报名人数已满")
        return redirect('student_activity_detail', pk=pk)
    
    ActivityRegistration.objects.create(
        activity=activity,
        user=request.user,
        school=request.school
    )
    
    messages.success(request, "报名成功！")
    return redirect('student_activity_detail', pk=pk)


def activity_cancel_join(request, pk):
    """
    学生端 - 取消报名
    
    ✅ 后端权限校验：老师不参加学生活动！
    """
    if request.user.role in ['college_admin', 'school_admin', 'teacher']:
        messages.error(request, '指导老师身份，无需取消报名')
        return redirect('console_home')
    
    activity = get_object_or_404(Activity, pk=pk, school=request.school)
    
    registration = ActivityRegistration.objects.filter(
        activity=activity,
        user=request.user
    ).first()
    
    if registration:
        registration.delete()
        messages.success(request, "已取消报名")
    else:
        messages.error(request, "您未报名此活动")
    
    return redirect('student_activity_detail', pk=pk)


def my_activities(request):
    """
    学生端 - 我的活动
    """
    if not request.user.is_authenticated:
        messages.error(request, "请先登录")
        return redirect('login')
    
    if not hasattr(request, 'school') or request.school is None:
        messages.error(request, "用户信息异常，请联系管理员")
        return redirect('home')
    
    registrations = ActivityRegistration.objects.filter(
        user=request.user,
        school=request.school
    ).select_related('activity')
    
    return render(request, 'student/my_activities.html', {
        'registrations': registrations
    })


def activity_count(request, pk):
    """
    实时获取报名人数
    
    AJAX接口，5秒刷新一次
    """
    activity = get_object_or_404(Activity, pk=pk, school=request.school)
    return JsonResponse({'count': activity.joined_count()})
