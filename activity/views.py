"""
活动模块 - 视图层
==================

审批流核心视图

包含：
1. 待办列表
2. 审批通过/驳回
3. 活动详情
"""

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from .models import Activity
from core.permissions import role_required, level_required, ROLE_LEVEL


def home(request):
    """首页 - 公开访问，无需登录"""
    return render(request, 'home.html')


@role_required(['director', 'president', 'college_admin', 'school_admin'])
def activity_list(request):
    """活动列表页"""
    if not hasattr(request, 'school') or request.school is None:
        return redirect('home')
    
    activities = Activity.objects.filter(school=request.school)
    return render(request, 'activity/list.html', {'activities': activities})


@role_required(['director', 'president', 'college_admin', 'school_admin'])
def approval_pending(request):
    """
    我的待审批列表
    
    根据用户的权限等级，只显示该轮到他审批的活动
    """
    user_level = ROLE_LEVEL.get(request.user.role, 0)
    
    # 只显示：
    # 1. 状态是待审批
    # 2. 当前审批级别正好等于用户级别
    # 例：部长级别=1，只显示待部长初审的
    pending_activities = Activity.objects.filter(
        school=request.school,
        status=f'pending_{user_level}'
    )
    
    return render(request, 'activity/pending.html', {
        'activities': pending_activities,
        'count': pending_activities.count()
    })


@level_required(1)
def activity_approve(request, pk):
    """
    通过审批
    
    自动流转到下一级：
    部长通过 → 社长待审批
    社长通过 → 院长待审批
    ...以此类推
    """
    activity = get_object_or_404(Activity, pk=pk, school=request.school)
    
    try:
        activity.approve(request.user, comment=request.POST.get('comment', ''))
        messages.success(request, f"审批通过！活动已自动流转到下一级")
    except ValueError as e:
        messages.error(request, str(e))
    
    return redirect('approval_pending')


@level_required(1)
def activity_reject(request, pk):
    """
    驳回活动
    
    不管到哪一级，一律打回草稿状态
    """
    activity = get_object_or_404(Activity, pk=pk, school=request.school)
    reason = request.POST.get('reason', '未说明原因')
    
    activity.reject(request.user, reason=reason)
    messages.warning(request, f"已驳回活动，原因：{reason}")
    
    return redirect('approval_pending')


@level_required(2)
def activity_create(request):
    """创建活动"""
    return render(request, 'activity/form.html', {'title': '创建活动'})


# ==============================================
# 普通学生端视图 - 不需要特殊权限
# ==============================================

def student_activity_list(request):
    """
    普通学生看到的活动列表
    
    ✅ 只显示审批通过的活动
    ✅ 不显示草稿、审批中、已驳回的
    ✅ 显示已报名人数
    """
    if not hasattr(request, 'school') or request.school is None:
        return redirect('home')
    
    activities = Activity.objects.filter(
        school=request.school,
        status='approved'
    ).order_by('-start_time')
    
    # 标记每个活动用户是否已报名
    if request.user.is_authenticated:
        for activity in activities:
            activity.user_joined = activity.is_user_joined(request.user)
    
    return render(request, 'activity/student_list.html', {
        'activities': activities
    })


def student_activity_detail(request, pk):
    """活动详情页"""
    activity = get_object_or_404(Activity, pk=pk, school=request.school, status='approved')
    user_joined = activity.is_user_joined(request.user) if request.user.is_authenticated else False
    
    return render(request, 'activity/detail.html', {
        'activity': activity,
        'user_joined': user_joined,
        'joined_count': activity.joined_count()
    })


"""
⚠️  activity_join / activity_cancel_join 已移至 views_student.py
    消除重复代码！统一权限校验！
"""



def student_my_activities(request):
    """我的活动"""
    if not request.user.is_authenticated:
        messages.error(request, "请先登录")
        return redirect('login')
    
    from .models import ActivityRegistration
    registrations = ActivityRegistration.objects.filter(
        user=request.user,
        school=request.school
    ).select_related('activity').order_by('-registered_at')
    
    return render(request, 'activity/my_activities.html', {
        'registrations': registrations
    })
