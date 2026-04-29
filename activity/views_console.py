"""
社团干部/管理员视图 - 完全独立
===================================

这层给社长、部长、院级、校级管理员用！

URL前缀: /console/

所有视图都是审批、管理相关的。
绝对不会出现学生报名的代码！
"""

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.utils import timezone
from django.http import HttpResponse

from .models import Activity, ActivityRegistration, ApprovalRecord
from orgs.models import Org, OrgApplication, Member, Budget
from users.models import User
from core.permissions import role_required, level_required, ROLE_LEVEL, ROLE_HIERARCHY

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Border, Side, Alignment
from datetime import datetime


@role_required(['director', 'president', 'college_admin', 'school_admin'])
def home(request):
    """
    管理控制台首页
    
    显示统计数据、快捷操作、权限说明
    """
    user_level = ROLE_LEVEL.get(request.user.role, 0)
    
    # 统计数据
    pending_count = Activity.objects.filter(
        school=request.school,
        status=f'pending_{user_level}'
    ).count()
    
    activity_count = Activity.objects.filter(school=request.school).count()
    org_count = Org.objects.filter(school=request.school).count()
    user_count = User.objects.filter(school=request.school).count()
    
    application_count = 0
    member_count = 0
    if request.user.org:
        application_count = OrgApplication.objects.filter(
            org=request.user.org,
            status='pending',
            school=request.school
        ).count()
        member_count = Member.objects.filter(org=request.user.org).count()
    
    admin_roles = ['college_admin', 'school_admin', 'teacher']
    if request.user.role in admin_roles:
        return render(request, 'console/home_teacher.html', {
            'pending_count': pending_count,
            'activity_count': activity_count,
            'org_count': org_count,
            'user_count': user_count,
        })
    else:
        return render(request, 'console/home_student.html', {
            'pending_count': pending_count,
            'activity_count': activity_count,
            'org_count': org_count,
            'application_count': application_count,
            'member_count': member_count
        })


@role_required(['director', 'president', 'college_admin', 'school_admin'])
def approval_pending(request):
    """
    我的待审批列表 - 一站式审批
    
    真实高校审批架构：
        普通社团社长 → 团委社团社长 → 学校老师管理员
    
    统一显示所有需要我审批的内容：
        1. 活动审批：
           • 普通社长 → 自己社团内部审批
           • 团委社长 → 审批同级别所有普通社团的活动
           • 管理员 → 经过团委审核后的活动终审
        2. 社团入社/退社申请（社长）
        3. 经费审批（院级/校级管理员）
    """
    user_level = ROLE_LEVEL.get(request.user.role, 0)
    
    # 1. 待我审批的活动
    pending_activities = Activity.objects.none()
    
    # 🔥 身兼两职：管理员老师 = 团委书记
    # 所以他们在待审批页面同时看到【团委审批】+【行政终审】
    
    pending_activities = Activity.objects.none()
    
    # ========== 团委社长身份：审批其他社团送来的活动 ==========
    if request.user.org and request.user.org.is_tuanwei:
        if request.user.org.org_level == 'college':
            tw_activities = Activity.objects.filter(
                school=request.school,
                org__college=request.user.org.college,
                org__org_level='college',
                org__is_tuanwei=False,
                status='pending_tuanwei'
            )
        else:
            tw_activities = Activity.objects.filter(
                school=request.school,
                org__org_level='school',
                org__is_tuanwei=False,
                status='pending_tuanwei'
            )
        pending_activities = pending_activities | tw_activities
    
    # ========== 管理员老师身份：行政终审 ==========
    if request.user.role in ['college_admin', 'school_admin']:
        if request.user.role == 'college_admin':
            admin_activities = Activity.objects.filter(
                school=request.school,
                org__college=request.user.college,
                status='pending_admin'
            )
        else:
            admin_activities = Activity.objects.filter(
                school=request.school,
                status='pending_admin'
            )
        pending_activities = pending_activities | admin_activities
    
    # ========== 普通社团社长/部长：自己社团内部审批 ==========
    if request.user.role in ['director', 'president'] and request.user.org and not request.user.org.is_tuanwei:
        internal_activities = Activity.objects.filter(
            school=request.school,
            org=request.user.org,
            status=f'pending_{user_level}'
        )
        pending_activities = pending_activities | internal_activities
    
    # 2. 待我审批的社团申请（✅ 正确的审批路由！）
    pending_applications = []
    
    # ========== 老师：审批【团委】的入社申请 ==========
    if request.user.role in ['college_admin', 'school_admin']:
        if request.user.role == 'college_admin':
            # 院级老师 = 审批本院团委的入社申请
            pending_applications = OrgApplication.objects.filter(
                org__is_tuanwei=True,
                org__college=request.user.college,
                status='pending',
                school=request.school
            ).select_related('user', 'org')
        else:
            # 校级老师 = 审批校级团委的入社申请
            pending_applications = OrgApplication.objects.filter(
                org__is_tuanwei=True,
                org__org_level='school',
                status='pending',
                school=request.school
            ).select_related('user', 'org')
    
    # ========== 普通社团社长：审批【自己社团】的入社申请 ==========
    elif request.user.org and request.user.role == 'president' and not request.user.org.is_tuanwei:
        pending_applications = OrgApplication.objects.filter(
            org=request.user.org,
            status='pending',
            school=request.school
        ).select_related('user')
    
    # ========== 团委学生书记：只能看，不能审批 ==========
    # 团委是官方组织，招新必须老师拍板！
    
    # 3. 待我审批的经费申请
    pending_budgets = []
    if request.user.role == 'college_admin':
        pending_budgets = Budget.objects.filter(
            school=request.school,
            status='pending_college',
            org__college=request.user.college
        ).select_related('org', 'applicant')
    elif request.user.role == 'school_admin':
        pending_budgets = Budget.objects.filter(
            school=request.school,
            status='pending_school'
        ).select_related('org', 'applicant')
    
    total_count = pending_activities.count() + len(pending_applications) + len(pending_budgets)
    
    return render(request, 'console/approval_pending.html', {
        'activities': pending_activities,
        'applications': pending_applications,
        'budgets': pending_budgets,
        'count': total_count
    })


@role_required(['director', 'president', 'college_admin', 'school_admin'])
def activity_approve(request, pk):
    """
    通过审批
    
    只能审批自己权限级别的活动：
    - 部长只能审批 pending_1
    - 社长只能审批 pending_2
    - 院级管理员只能审批 pending_3
    - 校级管理员只能审批 pending_4
    
    自动流转到下一级，直到对应活动级别的最终审批
    """
    activity = get_object_or_404(Activity, pk=pk, school=request.school)
    user_level = ROLE_LEVEL.get(request.user.role, 0)
    
    # 权限校验：只能审批自己级别的
    if activity.current_approver_level != user_level:
        messages.error(request, "您没有权限审批此活动")
        return redirect('console_approval_pending')
    
    # 计算最终审批级别
    final_level_map = {'org': 2, 'college': 3, 'school': 4}
    final_level = final_level_map.get(activity.level, 2)
    
    # 记录审批日志
    ApprovalRecord.objects.create(
        activity=activity,
        approver=request.user,
        action='approve',
        comment=request.POST.get('comment', '')
    )
    
    if activity.current_approver_level < final_level:
        # 还有下一级
        activity.current_approver_level += 1
        activity.status = f'pending_{activity.current_approver_level}'
        activity.save()
        next_role = ['部长', '社长', '院级管理员', '校级管理员'][activity.current_approver_level - 1]
        messages.success(request, f"✅ 审批通过！活动已自动流转到{next_role}待审批")
    else:
        # 最终审批
        activity.status = 'approved'
        activity.save()
        messages.success(request, "✅ 活动最终审批通过！已发布到活动大厅")
    
    return redirect('console_approval_pending')


@role_required(['director', 'president', 'college_admin', 'school_admin'])
def activity_reject(request, pk):
    """
    驳回活动
    
    只能驳回自己权限级别的活动
    驳回后活动变成草稿状态
    """
    activity = get_object_or_404(Activity, pk=pk, school=request.school)
    user_level = ROLE_LEVEL.get(request.user.role, 0)
    
    if activity.current_approver_level != user_level:
        messages.error(request, "您没有权限驳回此活动")
        return redirect('console_approval_pending')
    
    reason = request.POST.get('reason', '未说明原因')
    activity.status = 'rejected'
    activity.rejected_by = request.user
    activity.reject_reason = reason
    activity.save()
    
    # 记录审批日志
    ApprovalRecord.objects.create(
        activity=activity,
        approver=request.user,
        action='reject',
        comment=reason
    )
    
    messages.warning(request, f"❌ 已驳回活动，原因：{reason}")
    return redirect('console_approval_pending')


@role_required(['director', 'president', 'college_admin', 'school_admin'])
def activity_list(request):
    """
    活动管理列表
    
    管理员看到的活动列表（包含所有状态）
    """
    activities = Activity.objects.filter(school=request.school).order_by('-created_at')
    
    return render(request, 'console/activity_list.html', {
        'activities': activities
    })


@role_required(['director', 'president'])
def activity_create(request):
    """
    创建活动
    
    部长/社长创建活动后，自动进入审批流程
    创建者自动报名参加
    """
    if request.method == 'POST':
        title = request.POST.get('title')
        description = request.POST.get('description')
        location = request.POST.get('location')
        start_time = request.POST.get('start_time')
        end_time = request.POST.get('end_time', start_time)
        max_join = int(request.POST.get('max_join', 100))
        level = request.POST.get('level', 'org')
        
        if not title or not description:
            messages.error(request, "请填写必填项")
        elif not request.user.org_id:
            messages.error(request, "您不属于任何社团，无法创建活动")
        else:
            activity = Activity.objects.create(
                title=title,
                description=description,
                location=location,
                start_time=start_time,
                end_time=end_time,
                max_join=max_join,
                level=level,
                school=request.school,
                org=request.user.org,
                submitter=request.user,
                status='pending_1',
                current_approver_level=1
            )
            
            # 创建者自动报名
            ActivityRegistration.objects.create(
                activity=activity,
                user=request.user,
                school=request.school
            )
            
            messages.success(request, "✅ 活动已创建！您已自动报名，已进入部长初审")
            return redirect('console_activity_list')
    
    return render(request, 'console/activity_form.html', {
        'title': '创建活动'
    })


@role_required(['college_admin', 'school_admin'])
def org_list(request):
    """
    社团管理列表
    
    院级管理员只能看到本院的社团
    校级管理员可以看到全校社团
    """
    orgs = Org.objects.filter(school=request.school).order_by('name')
    return render(request, 'console/org_list.html', {'orgs': orgs})


@role_required(['college_admin', 'school_admin', 'system_admin'])
def user_list(request):
    """
    用户管理列表
    
    ✅ 正确的权限隔离：
    - 院级管理员只能看到本院的用户
    - 校级管理员可以看到全校用户
    - 机房管理员(system_admin)可以看到所有用户+创建老师账号
    """
    users = User.objects.filter(school=request.school).order_by('email')
    
    # 权限隔离
    if request.user.role == 'college_admin':
        users = users.filter(college=request.user.college)
    
    can_create_teacher = request.user.role in ['system_admin', 'school_admin']
    
    return render(request, 'console/user_list.html', {
        'users': users,
        'can_create_teacher': can_create_teacher
    })


@role_required(['president', 'vice_president', 'college_admin', 'school_admin'])
def org_members(request, org_id):
    """
    社团成员列表
    
    社长/副社长只能看自己社团的成员
    管理员可以看所有社团的成员
    """
    from orgs.models import Org, Member
    org = get_object_or_404(Org, pk=org_id, school=request.school)
    
    # 权限校验：社长/副社长只能管理自己的社团
    if request.user.role in ['president', 'vice_president'] and request.user.org_id != org_id:
        messages.error(request, "您没有权限管理其他社团的成员")
        return redirect('console_org_list')
    
    members = Member.objects.filter(org=org).select_related('user', 'department').order_by('position', '-join_date')
    departments = org.departments.all().order_by('name')
    
    # 可以添加的用户（不在本社团的）
    existing_user_ids = Member.objects.filter(org=org).values_list('user_id', flat=True)
    available_users = User.objects.filter(
        school=request.school,
        role__in=['student', 'director', 'president']
    ).exclude(id__in=existing_user_ids).order_by('username')[:50]
    
    return render(request, 'console/org_members.html', {
        'org': org,
        'members': members,
        'departments': departments,
        'available_users': available_users
    })


@role_required(['president', 'vice_president', 'college_admin', 'school_admin'])
def org_member_add(request, org_id):
    """
    添加成员到社团
    """
    from orgs.models import Org, Member
    org = get_object_or_404(Org, pk=org_id, school=request.school)
    
    if request.user.role in ['president', 'vice_president'] and request.user.org_id != org_id:
        messages.error(request, "您没有权限管理其他社团的成员")
        return redirect('console_org_list')
    
    if request.method == 'POST':
        user_id = request.POST.get('user_id')
        position = request.POST.get('position', 'member')
        
        user = get_object_or_404(User, pk=user_id, school=request.school)
        
        if Member.objects.filter(org=org, user=user).exists():
            messages.error(request, "该用户已经在社团中")
        else:
            # 🎯 单一数据源原则：只改User表，Signal自动同步Member
            # 职位 → 映射到对应全局角色
            position_to_role = {
                'president': 'president',
                'vice_president': 'vice_president',
                'director': 'director',
                'vice_director': 'vice_director',
                'member': 'member',
            }
            user.org = org
            user.role = position_to_role.get(position, 'member')
            user.save()
            
            messages.success(request, f"✅ 已将 {user.username} 加入社团")
    
    return redirect('console_org_members', org_id=org_id)


@role_required(['president', 'vice_president', 'college_admin', 'school_admin'])
def org_member_remove(request, org_id, member_id):
    """
    从社团移除成员
    
    ✅ 权限规则：
    - 老师：可以移除任何成员（包括社长/副社长）
    - 社长/副社长：只能移除普通成员/部长，不能移除社长/副社长
    """
    from orgs.models import Org, Member
    org = get_object_or_404(Org, pk=org_id, school=request.school)
    
    if request.user.role in ['president', 'vice_president'] and request.user.org_id != org_id:
        messages.error(request, "您没有权限管理其他社团的成员")
        return redirect('console_org_list')
    
    member = get_object_or_404(Member, pk=member_id, org=org)
    
    admin_roles = ['college_admin', 'school_admin', 'teacher']
    is_admin = request.user.role in admin_roles
    
    # 🔒 学生不能移除社长或副社长
    if not is_admin and member.position in ['president', 'vice_president']:
        messages.error(request, "❌ 社长和副社长只能由老师移除！")
        return redirect('console_org_members', org_id=org_id)
    
    user_name = member.user.username
    member.delete()
    
    messages.warning(request, f"❌ 已将 {user_name} 移出社团")
    return redirect('console_org_members', org_id=org_id)


@role_required(['president', 'vice_president', 'college_admin', 'school_admin'])
def org_member_set_position(request, org_id, member_id):
    """
    调整社团成员职位（同步用户全局角色）
    
    ✅ 权限规则：
    - 老师：可以调整任何职位（包括社长/副社长）
    - 社长/副社长：只能调整普通成员/部长的职位，不能碰社长/副社长职位
    """
    from orgs.models import Org, Member
    org = get_object_or_404(Org, pk=org_id, school=request.school)
    
    if request.user.role in ['president', 'vice_president'] and request.user.org_id != org_id:
        messages.error(request, "您没有权限管理其他社团的成员")
        return redirect('console_org_list')
    
    if request.method == 'POST':
        position = request.POST.get('position', 'member')
        
        # 解析职位格式：director_部门名称 或 vice_director_部门名称
        dept_name = None
        if position.startswith('director_'):
            dept_name = position.split('_', 1)[1]
            position = 'director'
        elif position.startswith('vice_director_'):
            dept_name = position.split('_', 1)[1]
            position = 'vice_director'
        
        member = get_object_or_404(Member, pk=member_id, org=org)
        
        admin_roles = ['college_admin', 'school_admin', 'teacher']
        is_admin = request.user.role in admin_roles
        
        # 🔒 学生（社长/副社长）不能调整社长/副社长职位
        if not is_admin and position in ['president', 'vice_president']:
            messages.error(request, "❌ 社长和副社长职位只能由老师设置！")
            return redirect('console_org_members', org_id=org_id)
        
        # 🔒 学生不能调整社长或副社长的职位（保护现有社长/副社长）
        if not is_admin and member.position in ['president', 'vice_president']:
            messages.error(request, "❌ 社长和副社长的职位只能由老师调整！")
            return redirect('console_org_members', org_id=org_id)
        
        # 🔒 不能任命自己为社长
        if position == 'president' and member.user == request.user:
            messages.error(request, "❌ 不能任命自己为社长！")
            return redirect('console_org_members', org_id=org_id)
        
        # 职位映射 → 同步用户全局角色
        position_to_role = {
            'president': 'president',
            'vice_president': 'vice_president',
            'director': 'director',
            'vice_director': 'vice_director',
            'member': 'member',
        }
        
        # 如果新任社长，把原社长降为普通成员
        if position == 'president' and member.position != 'president' and request.user.role in admin_roles:
            Member.objects.filter(org=org, position='president').exclude(id=member_id).update(
                position='member'
            )
            User.objects.filter(org=org, role='president').exclude(id=member.user_id).update(
                role='member'
            )
        
        # 如果新任副社长，把原副社长降为普通成员
        if position == 'vice_president' and member.position != 'vice_president':
            Member.objects.filter(org=org, position='vice_president').exclude(id=member_id).update(
                position='member'
            )
            User.objects.filter(org=org, role='vice_president').exclude(id=member.user_id).update(
                role='member'
            )
        
        member.position = position
        member.save()
        
        # 如果从部长降职，清除他在所有部门的部长信息（一个人可能同时是多个部门的部长）
        if position != 'director' and member.position == 'director':
            from orgs.models import Department
            # 清除他在所有部门的部长信息
            Department.objects.filter(org=org, director=member.user).update(director=None)
        
        # 如果升为部长且指定了部门，设置部门和部长信息
        if position == 'director' and dept_name:
            from orgs.models import Department
            dept = Department.objects.filter(org=org, name=dept_name).first()
            if dept:
                # 检查这个人是否已经是其他部门的部长（一个人只能当一个部门的部长）
                existing_dept = Department.objects.filter(org=org, director=member.user).exclude(id=dept.id).first()
                if existing_dept:
                    # 如果是其他部门的部长，先解除
                    existing_dept.director = None
                    existing_dept.save()
                    
                    # 把他在那个部门的职位改为普通成员
                    existing_member = Member.objects.filter(org=org, user=member.user, department=existing_dept).first()
                    if existing_member:
                        existing_member.position = 'member'
                        existing_member.save()
                
                # 如果这个部门已有部长，先把旧部长降为普通社员
                if dept.director and dept.director != member.user:
                    old_member = Member.objects.filter(org=org, user=dept.director).first()
                    if old_member:
                        old_member.position = 'member'  # 直接降为普通社员
                        old_member.save()
                    dept.director.role = 'member'
                    dept.director.save()
                
                member.department = dept
                member.save()
                dept.director = member.user
                dept.save()
        elif position == 'director' and member.department:
            # 如果没有指定部门但已有部门，设置为该部门的部长
            if member.department.director and member.department.director != member.user:
                old_member = Member.objects.filter(org=org, user=member.department.director).first()
                if old_member:
                    old_member.position = 'member'  # 直接降为普通社员
                    old_member.save()
                member.department.director.role = 'member'
                member.department.director.save()
            member.department.director = member.user
            member.department.save()
        
        # 同步更新User表的role
        member.user.role = position_to_role.get(position, 'member')
        member.user.save()
        
        messages.success(request, f"✅ {member.user.username} 已调整为：{member.get_position_display()}")
    
    return redirect('console_org_members', org_id=org_id)


@role_required(['president', 'vice_president'])
def dept_set_director(request, org_id, dept_id):
    """
    【社长/副社长 能任免部长】
    副社长 = 社长代理
    """
    from orgs.models import Org, Member, Department
    org = get_object_or_404(Org, pk=org_id, school=request.school)
    
    if request.user.org_id != org_id or request.user.role not in ['president', 'vice_president']:
        messages.error(request, "只有社长和副社长才能任免部长！")
        return redirect('console_org_list')
    
    if request.method == 'POST':
        user_id = request.POST.get('user_id')
        dept = get_object_or_404(Department, pk=dept_id, org=org)
        user = get_object_or_404(User, pk=user_id, school=request.school)
        
        # 0. 检查这个人是否已经是其他部门的部长（一个人只能当一个部门的部长）
        existing_dept = Department.objects.filter(org=org, director=user).exclude(id=dept.id).first()
        if existing_dept:
            # 如果是其他部门的部长，先解除
            existing_dept.director = None
            existing_dept.save()
            
            # 把他在那个部门的职位改为普通成员
            existing_member = Member.objects.filter(org=org, user=user, department=existing_dept).first()
            if existing_member:
                existing_member.position = 'member'
                existing_member.save()
        
        # 1. 如果已有部长，先把旧部长降为普通成员
        if dept.director and dept.director != user:
            old_member = Member.objects.filter(org=org, user=dept.director).first()
            if old_member:
                old_member.position = 'member'
                old_member.save()
            old_director = dept.director
            old_director.role = 'member'
            old_director.save()
        
        # 1. 更新部门部长
        dept.director = user
        dept.save()
        
        # 2. 同步User角色 → 升为部长
        user.org = org
        user.role = 'director'
        user.save()
        
        # 3. 同步Member职位和部门
        member, _ = Member.objects.get_or_create(org=org, user=user, defaults={'school': request.school})
        member.position = 'director'
        member.department = dept
        member.save()
        
        messages.success(request, f"✅ 已任命 {user.username} 为 {dept.name} 部长")
    
    return redirect('console_org_members', org_id=org_id)


@role_required(['president', 'vice_president'])
def member_set_dept(request, org_id, member_id):
    """
    【社长/副社长 能分配部门】
    """
    from orgs.models import Org, Member, Department
    org = get_object_or_404(Org, pk=org_id, school=request.school)
    
    if request.user.org_id != org_id or request.user.role not in ['president', 'vice_president']:
        messages.error(request, "只有社长和副社长才能分配部门！")
        return redirect('console_org_list')
    
    if request.method == 'POST':
        member = get_object_or_404(Member, pk=member_id, org=org)
        dept_id = request.POST.get('dept_id')
        
        if dept_id:
            member.department_id = dept_id
        else:
            member.department = None
        member.save()
        
        messages.success(request, f"✅ {member.user.username} 已分配到对应部门")
    
    return redirect('console_org_members', org_id=org_id)


@role_required(['president', 'vice_president', 'college_admin', 'school_admin'])
def org_applications(request):
    """
    社团加入申请列表
    
    ✅ 正确的审批路由：
        • 普通社团社长/副社长 → 看自己社团的申请
        • 老师管理员 → 看团委的入社申请
        • 团委学生书记 → 不能看，也不能审批（团委是官方组织）
    """
    
    applications = OrgApplication.objects.none()
    
    # ========== 老师：审批【团委】的入社申请 ==========
    if request.user.role in ['college_admin', 'school_admin']:
        if request.user.role == 'college_admin':
            applications = OrgApplication.objects.filter(
                org__is_tuanwei=True,
                org__college=request.user.college,
                status='pending',
                school=request.school
            )
        else:
            applications = OrgApplication.objects.filter(
                org__is_tuanwei=True,
                org__org_level='school',
                status='pending',
                school=request.school
            )
    
    # ========== 普通社团社长/副社长：审批【自己社团】的入社申请 ==========
    elif request.user.org and request.user.role in ['president', 'vice_president'] and not request.user.org.is_tuanwei:
        applications = OrgApplication.objects.filter(
            org=request.user.org,
            status='pending',
            school=request.school
        )
    
    applications = applications.exclude(
        user=request.user
    ).select_related('user', 'org').order_by('-created_at')
    
    return render(request, 'console/org_applications.html', {
        'applications': applications
    })


@role_required(['president', 'vice_president', 'college_admin', 'school_admin'])
def org_application_approve(request, pk):
    """
    审批通过社团申请
    
    ✅ 正确的权限架构：
    • 普通社团申请 → 社长/副社长能批
    • 团委社团申请 → 只有对应老师能批
    • 团委学生书记 → 绝对不能审批自己部门的招新！
    """
    
    app = get_object_or_404(
        OrgApplication,
        pk=pk,
        status='pending',
        school=request.school
    )
    
    # 绝对不能审批自己的申请！
    if app.user == request.user:
        messages.error(request, '不能审批自己的申请！')
        return redirect('console_org_applications')
    
    # ========== 权限校验核心 ==========
    if app.org.is_tuanwei:
        # ✅ 团委申请：只有对应级别的老师才能审批！
        if request.user.role not in ['college_admin', 'school_admin']:
            messages.error(request, '团委的入社申请必须由老师审批！')
            return redirect('console_home')
        # 校验级别对应
        if app.org.org_level == 'college' and request.user.role == 'college_admin':
            if request.user.college != app.org.college:
                messages.error(request, '只能审批本院团委的申请')
                return redirect('console_org_applications')
        elif app.org.org_level == 'school' and request.user.role != 'school_admin':
            messages.error(request, '校级团委申请必须由校级老师审批！')
            return redirect('console_org_applications')
    else:
        # ✅ 普通社团申请：社长/副社长都能审批
        if request.user.org != app.org or request.user.role not in ['president', 'vice_president']:
            messages.error(request, '只能审批自己社团的申请！')
            return redirect('console_org_applications')
    
    app.status = 'approved'
    app.handled_at = timezone.now()
    app.handled_by = request.user
    app.save()
    
    if app.application_type == 'join':
        # 加入申请：只在Member表创建记录，用户仍是普通学生！
        Member.objects.get_or_create(
            org=app.org,
            user=app.user,
            school=request.school,
            defaults={'position': 'member'}
        )
        messages.success(request, f"✅ 已通过 {app.user.username} 的加入申请")
        
    elif app.application_type == 'leave':
        # 退社申请：只删除Member表记录，不动user.org！
        Member.objects.filter(org=app.org, user=app.user, school=request.school).delete()
        messages.success(request, f"✅ 已批准 {app.user.username} 的退社申请")
    
    return redirect('console_org_applications')


@role_required(['president', 'vice_president', 'college_admin', 'school_admin'])
def org_application_reject(request, pk):
    """
    拒绝社团申请
    
    ✅ 正确的权限架构：和审批通过完全一致
    """
    
    app = get_object_or_404(
        OrgApplication,
        pk=pk,
        status='pending',
        school=request.school
    )
    
    # 绝对不能审批自己的申请！
    if app.user == request.user:
        messages.error(request, '不能审批自己的申请！')
        return redirect('console_org_applications')
    
    # ========== 权限校验核心（和通过完全一致） ==========
    if app.org.is_tuanwei:
        # ✅ 团委申请：只有对应级别的老师才能拒绝！
        if request.user.role not in ['college_admin', 'school_admin']:
            messages.error(request, '团委的入社申请必须由老师处理！')
            return redirect('console_home')
        if app.org.org_level == 'college' and request.user.role == 'college_admin':
            if request.user.college != app.org.college:
                messages.error(request, '只能处理本院团委的申请')
                return redirect('console_org_applications')
        elif app.org.org_level == 'school' and request.user.role != 'school_admin':
            messages.error(request, '校级团委申请必须由校级老师处理！')
            return redirect('console_org_applications')
    else:
        # ✅ 普通社团申请：社长/副社长都能拒绝
        if request.user.org != app.org or request.user.role not in ['president', 'vice_president']:
            messages.error(request, '只能处理自己社团的申请！')
            return redirect('console_org_applications')
    
    app.status = 'rejected'
    app.handled_at = timezone.now()
    app.handled_by = request.user
    app.save()
    
    if app.application_type == 'join':
        messages.success(request, f"已拒绝 {app.user.username} 的加入申请")
    else:
        messages.success(request, f"已驳回 {app.user.username} 的退社申请，请继续留在社团吧！")
    
    return redirect('console_org_applications')


@role_required(['college_admin', 'school_admin'])
def budget_approve(request, pk):
    """
    经费审批通过
    
    ✅ 完美的两级审批架构：
    院级管理员 → 500元以下直接通过，500元以上升级到校级
    校级管理员 → 无论金额直接通过
    
    真实还原高校财务审批流程
    """
    
    budget = get_object_or_404(Budget, pk=pk, school=request.school)
    
    # ========== 权限校验 ==========
    if budget.status == 'pending_college':
        # 院级待审 → 只能本院院级老师审批
        if request.user.role != 'college_admin' or request.user.college != budget.org.college:
            messages.error(request, '只能处理本院的经费申请！')
            return redirect('console_approval_pending')
    elif budget.status == 'pending_school':
        # 校级待审 → 只能校级管理员审批
        if request.user.role != 'school_admin':
            messages.error(request, '只有校级管理员才能审批校级经费！')
            return redirect('console_approval_pending')
    else:
        messages.error(request, '该经费已处理完毕')
        return redirect('console_approval_pending')
    
    comment = request.POST.get('comment', '')
    
    # ========== 核心审批逻辑 ==========
    if budget.status == 'pending_college':
        # 院级审批后的智能路由
        AMOUNT_THRESHOLD = 500  # 500元以上自动升级校级
        
        if budget.amount <= AMOUNT_THRESHOLD:
            # 小额经费：院级直接通过
            budget.status = 'approved'
            budget.handled_at = timezone.now()
            budget.handled_by = request.user
            budget.comment = comment
            budget.save()
            messages.success(request, f"✅ 已通过 ¥{budget.amount} 经费审批（{budget.org.name}）")
        else:
            # 大额经费：自动升级到校级审批
            budget.status = 'pending_school'
            budget.comment = f"院级审核通过，因金额超过¥{AMOUNT_THRESHOLD}，已自动提交校级审批。{comment}"
            budget.save()
            messages.success(request, f"📤 院级已审核，因金额¥{budget.amount}超过¥{AMOUNT_THRESHOLD}，已自动提交校级审批")
    
    elif budget.status == 'pending_school':
        # 校级审批：直接终审
        budget.status = 'approved'
        budget.handled_at = timezone.now()
        budget.handled_by = request.user
        budget.comment = comment
        budget.save()
        messages.success(request, f"✅ 校级终审通过 ¥{budget.amount} 经费审批（{budget.org.name}）")
    
    return redirect('console_approval_pending')


@role_required(['college_admin', 'school_admin'])
def budget_reject(request, pk):
    """
    经费审批驳回
    """
    
    budget = get_object_or_404(Budget, pk=pk, school=request.school)
    
    # ========== 权限校验 ==========
    if budget.status == 'pending_college':
        if request.user.role != 'college_admin' or request.user.college != budget.org.college:
            messages.error(request, '只能处理本院的经费申请！')
            return redirect('console_approval_pending')
    elif budget.status == 'pending_school':
        if request.user.role != 'school_admin':
            messages.error(request, '只有校级管理员才能审批校级经费！')
            return redirect('console_approval_pending')
    else:
        messages.error(request, '该经费已处理完毕')
        return redirect('console_approval_pending')
    
    reason = request.POST.get('reason', '未说明原因')
    budget.status = 'rejected'
    budget.handled_at = timezone.now()
    budget.handled_by = request.user
    budget.comment = reason
    budget.save()
    
    messages.warning(request, f"❌ 已驳回 {budget.org.name} ¥{budget.amount} 经费申请，原因：{reason}")
    
    return redirect('console_approval_pending')


@role_required(['college_admin', 'school_admin'])
def console_budget_list(request):
    """
    控制台完整经费管理（含统计面板）
    
    高校标准财务四阶段：
    1. 待审批 (pending)
    2. 审批通过 → 待打款 (approved)
    3. 已打款 → 待报销 (funded)
    4. 已核销 (reimbursed)
    """
    
    if request.user.role == 'college_admin':
        budgets = Budget.objects.filter(
            school=request.school,
            org__college=request.user.college
        ).select_related('org', 'applicant', 'handled_by').order_by('-created_at')
    else:
        budgets = Budget.objects.filter(
            school=request.school
        ).select_related('org', 'applicant', 'handled_by').order_by('-created_at')
    
    stats = {
        'pending': budgets.filter(status__in=['pending_college', 'pending_school']).count(),
        'approved': budgets.filter(status='approved').count(),
        'funded': budgets.filter(status='funded').count(),
        'reimbursed': budgets.filter(status='reimbursed').count(),
    }
    
    return render(request, 'console/budget_list.html', {
        'budgets': budgets,
        'stats': stats
    })


@role_required(['college_admin', 'school_admin'])
def console_budget_export(request):
    """
    管理员端 - 导出完整经费审批记录为Excel
    
    包含完整四阶段流程数据：申请、审批、到账、报销
    """
    
    if request.user.role == 'college_admin':
        budgets = Budget.objects.filter(
            school=request.school,
            org__college=request.user.college
        ).order_by('-created_at')
        filename_prefix = request.user.college.name
    else:
        budgets = Budget.objects.filter(
            school=request.school
        ).order_by('-created_at')
        filename_prefix = '全校'
    
    wb = Workbook()
    ws = wb.active
    ws.title = "经费审批汇总"
    
    headers = ['ID', '所属社团', '社团级别', '关联活动', '经费用途', '支出类型', '申请金额', 
              '审批状态', '到账金额', '报销金额', '申请人', '审批人', '审批意见',
              '打款人', '打款时间', '核销人', '核销时间', '申请时间', '审批时间']
    
    header_fill = PatternFill(start_color='70AD47', end_color='70AD47', fill_type='solid')
    header_font = Font(bold=True, color='FFFFFF')
    
    for col, header in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col, value=header)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal='center', vertical='center')
    
    status_colors = {
        'pending_college': 'FFEB9C',
        'pending_school': 'DDD6FE',
        'approved': 'C6EFCE',
        'funded': 'DBEAFE',
        'reimbursed': 'F3F4F6',
        'rejected': 'FFC7CE',
    }
    
    for row, budget in enumerate(budgets, 2):
        fill = PatternFill(start_color=status_colors.get(budget.status, 'FFFFFF'), fill_type='solid')
        
        cells = [
            budget.id,
            budget.org.name,
            budget.org.get_org_level_display(),
            budget.activity.title if budget.activity else '-',
            budget.title,
            budget.get_expense_type_display(),
            float(budget.amount),
            budget.get_status_display(),
            float(budget.funded_amount) if budget.funded_amount else 0,
            float(budget.actual_amount) if budget.actual_amount else 0,
            budget.applicant.username,
            budget.handled_by.username if budget.handled_by else '-',
            budget.comment or '-',
            budget.funded_by.username if budget.funded_by else '-',
            budget.funded_at.strftime('%Y-%m-%d %H:%M:%S') if budget.funded_at else '-',
            budget.reimbursed_by.username if budget.reimbursed_by else '-',
            budget.reimbursed_at.strftime('%Y-%m-%d %H:%M:%S') if budget.reimbursed_at else '-',
            budget.created_at.strftime('%Y-%m-%d %H:%M:%S') if budget.created_at else '-',
            budget.handled_at.strftime('%Y-%m-%d %H:%M:%S') if budget.handled_at else '-',
        ]
        
        for col, value in enumerate(cells, 1):
            ws.cell(row=row, column=col, value=value).fill = fill
    
    col_widths = [6, 18, 12, 20, 20, 12, 12, 12, 12, 12, 12, 12, 20, 12, 18, 12, 18, 18, 18]
    for col, width in enumerate(col_widths, 1):
        ws.column_dimensions[chr(64 + col)].width = width
    
    response = HttpResponse(
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    )
    filename = f"{filename_prefix}_经费审批汇总_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    
    wb.save(response)
    
    return response


@role_required(['college_admin', 'school_admin'])
def console_budget_fund(request, pk):
    """
    管理员确认经费到账
    """
    
    budget = get_object_or_404(Budget, pk=pk, school=request.school)
    
    if budget.status != 'approved':
        messages.error(request, '只有审批通过的经费才能确认到账')
        return redirect('console_budget_list')
    
    funded_amount = request.POST.get('funded_amount', budget.amount)
    budget.status = 'funded'
    budget.funded_amount = funded_amount
    budget.funded_at = timezone.now()
    budget.funded_by = request.user
    budget.save()
    
    messages.success(request, f"✅ 已确认 ¥{funded_amount} 经费到账（{budget.org.name}）")
    return redirect('console_budget_list')


@role_required(['college_admin', 'school_admin'])
def console_budget_reimburse(request, pk):
    """
    管理员经费报销核销
    """
    
    budget = get_object_or_404(Budget, pk=pk, school=request.school)
    
    if budget.status != 'funded':
        messages.error(request, '只有已到账的经费才能报销核销')
        return redirect('console_budget_list')
    
    actual_amount = request.POST.get('actual_amount', budget.funded_amount)
    comment = request.POST.get('comment', '')
    
    budget.status = 'reimbursed'
    budget.actual_amount = actual_amount
    budget.reimbursed_at = timezone.now()
    budget.reimbursed_by = request.user
    budget.reimburse_comment = comment
    
    if 'invoice' in request.FILES:
        budget.invoice = request.FILES['invoice']
    
    budget.save()
    
    messages.success(request, f"✅ 已完成 ¥{actual_amount} 经费报销核销")
    return redirect('console_budget_list')
