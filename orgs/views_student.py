"""
学生端 - 社团大厅视图
======================

浏览所有社团 → 申请加入 → 查看申请状态
"""

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse
from .models import Org, OrgApplication, Member, Budget
from activity.models import Activity
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Border, Side, Alignment
from datetime import datetime


@login_required
def org_list(request):
    """
    社团大厅 - 浏览所有社团
    """
    orgs = Org.objects.filter(
        school=request.school,
        is_active=True
    ).order_by('name')
    
    for org in orgs:
        # ✅ 真实高校：指导老师只是指导，不算社团成员！
        # 只算学生社长和正式社员，老师不算！
        member_users = set()
        
        for m in org.members.all():
            member_users.add(m.user_id)
        
        if org.president_id:
            member_users.add(org.president_id)
        
        org.member_count = len(member_users)
        
        if Member.objects.filter(org=org, user=request.user).exists():
            org.user_joined = True
        elif OrgApplication.objects.filter(
            org=org, 
            user=request.user, 
            status='pending'
        ).exists():
            org.application_pending = True
        else:
            org.user_joined = False
            org.application_pending = False
    
    return render(request, 'student/org_list.html', {
        'orgs': orgs
    })


@login_required
def org_detail(request, pk):
    """
    社团详情页
    """
    org = get_object_or_404(
        Org,
        pk=pk,
        school=request.school,
        is_active=True
    )
    
    # ✅ 真实高校：指导老师只是指导，不算社团成员！
    # 只算学生社长和正式社员，老师不算！
    member_users = set()
    for m in org.members.all():
        member_users.add(m.user_id)
    if org.president_id:
        member_users.add(org.president_id)
    member_count = len(member_users)
    
    is_member = Member.objects.filter(org=org, user=request.user).exists()
    
    # 区分加入申请和退社申请
    join_pending = OrgApplication.objects.filter(
        org=org,
        user=request.user,
        application_type='join',
        status='pending'
    ).exists()
    
    leave_pending = OrgApplication.objects.filter(
        org=org,
        user=request.user,
        application_type='leave',
        status='pending'
    ).exists()
    
    members = org.members.select_related('user')[:10]
    
    return render(request, 'student/org_detail.html', {
        'org': org,
        'member_count': member_count,
        'is_member': is_member,
        'has_pending': join_pending,
        'leave_pending': leave_pending,
        'members': members
    })


@login_required
def org_leave(request, pk):
    """
    申请退社
    
    🏛️  不是直接退出！走正规审批流程：
    1. 学生提交退社申请
    2. 社长控制台审批
    3. 审批通过后才正式退出
    
    ✅ 后端权限校验：老师不能退社
    """
    if request.user.role in ['college_admin', 'school_admin', 'teacher']:
        messages.error(request, '指导老师身份，无需退社')
        return redirect('console_home')
    
    org = get_object_or_404(
        Org,
        pk=pk,
        school=request.school
    )
    
    if not Member.objects.filter(org=org, user=request.user).exists():
        messages.error(request, "您不在这个社团")
        return redirect('student_org_detail', pk=pk)
    
    # 社长不能退社（得先转让）
    if request.user.role == 'president' and request.user.org == org:
        messages.error(request, "社长不能直接退社，请先转让社长职位")
        return redirect('student_org_detail', pk=pk)
    
    # 不能重复申请
    if OrgApplication.objects.filter(
        org=org,
        user=request.user,
        application_type='leave',
        status='pending'
    ).exists():
        messages.warning(request, "您已有退社申请正在审批中，请耐心等待")
        return redirect('student_org_detail', pk=pk)
    
    OrgApplication.objects.create(
        org=org,
        user=request.user,
        reason=request.POST.get('reason', '个人原因'),
        application_type='leave',
        school=request.school
    )
    
    messages.success(request, f"✅ 已提交退社申请，等待社长审批")
    return redirect('student_my_applications')


@login_required
def org_apply(request, pk):
    """
    申请加入社团
    
    ✅ 后端权限校验：
    1. 老师不能申请加入学生社团
    2. 社长不能申请加入自己的社团！
    3. 已经是成员不能申请
    """
    if request.user.role in ['college_admin', 'school_admin', 'teacher']:
        messages.error(request, '指导老师身份，不能申请加入学生社团')
        return redirect('console_home')
    
    org = get_object_or_404(
        Org,
        pk=pk,
        school=request.school,
        is_active=True
    )
    
    # 社长不能申请加入自己的社团！
    if org.president == request.user:
        messages.error(request, '您已经是该社团社长，无需申请')
        return redirect('student_org_detail', pk=pk)
    
    # 已经是社团成员不能申请
    if Member.objects.filter(org=org, user=request.user).exists():
        messages.error(request, '您已经是该社团成员了')
        return redirect('student_org_detail', pk=pk)
    
    if OrgApplication.objects.filter(
        org=org,
        user=request.user,
        status='pending'
    ).exists():
        messages.error(request, '您已有一个待审批的申请')
        return redirect('student_org_detail', pk=pk)
    
    if request.method == 'POST':
        reason = request.POST.get('reason', '').strip()
        
        if not reason:
            messages.error(request, '请填写申请理由')
        else:
            OrgApplication.objects.create(
                org=org,
                user=request.user,
                reason=reason,
                school=request.school
            )
            messages.success(request, '申请已提交，请等待社长审批！')
        
        return redirect('student_org_detail', pk=pk)
    
    return render(request, 'student/org_apply.html', {
        'org': org
    })


@login_required
def my_applications(request):
    """
    我的申请中心 - 统一管理所有申请记录
    
    一站式查看：
        1. 社团入社/退社申请
        2. 活动报名记录
        3. 未来可扩展更多类型
    
    架构准备：视图结构已支持分页扩展
    """
    from activity.models import ActivityRegistration
    
    # 1. 社团入社/退社申请
    org_apps = OrgApplication.objects.filter(
        user=request.user,
        school=request.school
    ).select_related('org').order_by('-created_at')
    
    # 2. 活动报名记录
    activity_regs = ActivityRegistration.objects.filter(
        user=request.user,
        school=request.school
    ).select_related('activity').order_by('-registered_at')
    
    return render(request, 'student/my_applications.html', {
        'org_applications': org_apps,
        'activity_registrations': activity_regs,
        'total_count': org_apps.count() + activity_regs.count()
    })


@login_required
def teacher_org_list(request):
    """
    教师端 - 社团信息查看

    ✅ 与学生端完全隔离！
    • 只显示社团信息
    • 无任何申请/报名入口
    • 教师专属UI
    """
    if request.user.role not in ['college_admin', 'school_admin', 'teacher']:
        messages.error(request, '您没有权限访问此页面')
        return redirect('home')

    orgs = Org.objects.filter(
        school=request.school,
        is_active=True
    ).order_by('name')

    for org in orgs:
        member_users = set()
        for m in org.members.all():
            member_users.add(m.user_id)
        if org.president_id:
            member_users.add(org.president_id)
        org.member_count = len(member_users)

    return render(request, 'teacher/org_list.html', {
        'orgs': orgs
    })


@login_required
def teacher_org_detail(request, pk):
    """
    教师端 - 社团详情查看

    ✅ 与学生端完全隔离！
    • 只显示社团信息
    • 无任何申请/报名入口
    • 教师专属UI
    """
    if request.user.role not in ['college_admin', 'school_admin', 'teacher']:
        messages.error(request, '您没有权限访问此页面')
        return redirect('home')

    org = get_object_or_404(
        Org,
        pk=pk,
        school=request.school,
        is_active=True
    )

    member_users = set()
    for m in org.members.all():
        member_users.add(m.user_id)
    if org.president_id:
        member_users.add(org.president_id)
    member_count = len(member_users)

    members = org.members.select_related('user')[:20]

    return render(request, 'teacher/org_detail.html', {
        'org': org,
        'member_count': member_count,
        'members': members
    })


@login_required
def teacher_activity_list(request):
    """
    教师端 - 活动信息查看

    ✅ 与学生端完全隔离！
    • 只显示活动信息
    • 无任何报名入口
    • 教师专属UI
    """
    if request.user.role not in ['college_admin', 'school_admin', 'teacher']:
        messages.error(request, '您没有权限访问此页面')
        return redirect('home')

    activities = Activity.objects.filter(
        school=request.school,
        status='approved'
    ).order_by('-start_time')

    for activity in activities:
        activity.joined_count = activity.joined_count()

    return render(request, 'teacher/activity_list.html', {
        'activities': activities
    })


@login_required
def teacher_activity_detail(request, pk):
    """
    教师端 - 活动详情查看

    ✅ 与学生端完全隔离！
    • 只显示活动信息
    • 无任何报名入口
    • 教师专属UI
    """
    if request.user.role not in ['college_admin', 'school_admin', 'teacher']:
        messages.error(request, '您没有权限访问此页面')
        return redirect('home')

    activity = get_object_or_404(
        Activity,
        pk=pk,
        school=request.school,
        status='approved'
    )

    joined_count = activity.joined_count()

    return render(request, 'teacher/activity_detail.html', {
        'activity': activity,
        'joined_count': joined_count
    })


@login_required
def budget_apply(request):
    """
    学生端 - 社团经费申请
    
    ✅ 完整真实高校财务流程：
    1. 关联具体活动
    2. 明细列支（品名/数量/单价/小计）
    3. 上传附件（活动方案、报价单）
    4. 自动按社团级别路由审批
    """
    
    if not request.user.org or request.user.role not in ['president', 'vice_president', 'director']:
        messages.error(request, '只有社团社长/副社长/部长才能提交经费申请')
        return redirect('student_org_list')
    
    # 获取本社团已审批的活动供选择
    activities = Activity.objects.filter(
        org=request.user.org,
        school=request.school,
        status='approved'
    ).order_by('-created_at')
    
    if request.method == 'POST':
        title = request.POST.get('title', '').strip()
        expense_type = request.POST.get('expense_type')
        amount = request.POST.get('amount', '')
        description = request.POST.get('description', '').strip()
        activity_id = request.POST.get('activity_id')
        
        item_names = request.POST.getlist('item_name[]')
        quantities = request.POST.getlist('quantity[]')
        unit_prices = request.POST.getlist('unit_price[]')
        
        if not title or not expense_type or not amount:
            messages.error(request, '请填写所有必填项')
            return redirect('budget_apply')
        
        try:
            amount = float(amount)
            if amount <= 0:
                messages.error(request, '申请金额必须大于0')
                return redirect('budget_apply')
        except ValueError:
            messages.error(request, '请输入有效的金额')
            return redirect('budget_apply')
        
        budget_details = []
        for i in range(len(item_names)):
            if item_names[i].strip():
                budget_details.append({
                    'item_name': item_names[i],
                    'quantity': int(quantities[i]) if quantities[i] else 1,
                    'unit_price': float(unit_prices[i]) if unit_prices[i] else 0,
                    'subtotal': int(quantities[i] or 1) * float(unit_prices[i] or 0)
                })
        
        budget = Budget.objects.create(
            org=request.user.org,
            applicant=request.user,
            title=title,
            expense_type=expense_type,
            amount=amount,
            description=description,
            budget_details=budget_details,
            school=request.school
        )
        
        if activity_id:
            budget.activity_id = activity_id
            budget.save()
        
        if 'attachment' in request.FILES:
            budget.attachment = request.FILES['attachment']
            budget.save()
        
        if request.user.org.org_level == 'school':
            messages.success(request, '✅ 经费申请已提交，将由校级管理员审批')
        else:
            messages.success(request, '✅ 经费申请已提交，将由院级管理员审批')
        
        return redirect('student_org_detail', request.user.org.pk)
    
    return render(request, 'student/budget_apply.html', {
        'org': request.user.org,
        'activities': activities
    })


@login_required
def budget_list(request):
    """
    学生端 - 社团经费申请记录
    """
    
    if not request.user.org or request.user.role not in ['president', 'director']:
        messages.error(request, '您没有权限查看此页面')
        return redirect('student_org_list')
    
    budgets = Budget.objects.filter(
        org=request.user.org,
        school=request.school
    ).order_by('-created_at')
    
    return render(request, 'student/budget_list.html', {
        'budgets': budgets
    })


@login_required
def budget_export(request):
    """
    导出本社团经费申请记录为Excel
    
    包含完整四阶段：申请、审批、到账、报销
    """
    
    if not request.user.org or request.user.role not in ['president', 'director']:
        messages.error(request, '您没有权限导出经费数据')
        return redirect('student_org_list')
    
    budgets = Budget.objects.filter(
        org=request.user.org,
        school=request.school
    ).order_by('-created_at')
    
    wb = Workbook()
    ws = wb.active
    ws.title = "经费申请记录"
    
    headers = ['ID', '关联活动', '经费用途', '支出类型', '申请金额', '审批状态', '到账金额', '报销金额', '审批人', '审批意见', '申请时间', '审批时间']
    
    header_fill = PatternFill(start_color='4472C4', end_color='4472C4', fill_type='solid')
    header_font = Font(bold=True, color='FFFFFF')
    
    for col, header in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col, value=header)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal='center', vertical='center')
    
    for row, budget in enumerate(budgets, 2):
        cells = [
            budget.id,
            budget.activity.title if budget.activity else '-',
            budget.title,
            budget.get_expense_type_display(),
            float(budget.amount),
            budget.get_status_display(),
            float(budget.funded_amount) if budget.funded_amount else 0,
            float(budget.actual_amount) if budget.actual_amount else 0,
            budget.handled_by.username if budget.handled_by else '-',
            budget.comment or '-',
            budget.created_at.strftime('%Y-%m-%d %H:%M'),
            budget.handled_at.strftime('%Y-%m-%d %H:%M') if budget.handled_at else '-',
        ]
        for col, value in enumerate(cells, 1):
            ws.cell(row=row, column=col, value=value)
        
        if budget.status == 'approved':
            fill = PatternFill(start_color='C6EFCE', end_color='C6EFCE', fill_type='solid')
        elif budget.status == 'rejected':
            fill = PatternFill(start_color='FFC7CE', end_color='FFC7CE', fill_type='solid')
        else:
            fill = PatternFill(start_color='FFEB9C', end_color='FFEB9C', fill_type='solid')
        
        for col in range(1, 13):
            ws.cell(row=row, column=col).fill = fill
    
    for col in range(1, 13):
        ws.column_dimensions[chr(64 + col)].width = 15
    
    response = HttpResponse(
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    )
    filename = f"{request.user.org.name}_经费申请记录_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    
    wb.save(response)
    
    return response
