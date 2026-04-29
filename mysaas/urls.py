"""
URL 配置 - 严格分层设计
========================

URL命名空间严格区分：

    普通学生端    /student/*      只让学生访问
    管理员后台    /console/*      只让干部/管理员访问
    系统管理      /system/*       只让系统管理员访问
    Django Admin  /admin/         只让管理员访问

这样的好处：
1. 代码结构清晰，一看URL就知道是给谁用的
2. 权限边界清晰，不会写着写着就越权了
3. 以后加功能，直接往对应的层里加
"""

from django.contrib import admin
from django.urls import path
from activity.views import home
from activity.views_student import (
    activity_list as student_activity_list,
    activity_detail as student_activity_detail,
    activity_join as student_activity_join,
    activity_cancel_join as student_activity_cancel_join,
    my_activities as student_my_activities,
    activity_count as student_activity_count,
)
from activity.views_console import (
    home as console_home,
    approval_pending as console_approval_pending,
    activity_list as console_activity_list,
    activity_create as console_activity_create,
    activity_approve as console_activity_approve,
    activity_reject as console_activity_reject,
    budget_approve as console_budget_approve,
    budget_reject as console_budget_reject,
    console_budget_list,
    console_budget_export,
    console_budget_fund,
    console_budget_reimburse,
    org_list as console_org_list,
    org_members as console_org_members,
    org_member_add as console_org_member_add,
    org_member_remove as console_org_member_remove,
    org_member_set_position as console_org_member_set_position,
    dept_set_director as console_dept_set_director,
    member_set_dept as console_member_set_dept,
    user_list as console_user_list,
    org_applications as console_org_applications,
    org_application_approve as console_org_application_approve,
    org_application_reject as console_org_application_reject,
)
from orgs.views_student import (
    org_list as student_org_list,
    org_detail as student_org_detail,
    org_apply as student_org_apply,
    org_leave as student_org_leave,
    my_applications as student_my_applications,
    teacher_org_list,
    teacher_org_detail,
    teacher_activity_list,
    teacher_activity_detail,
    budget_apply,
    budget_list,
    budget_export,
)
from users.views import user_login, user_register, user_logout, profile, verify_email, user_edit as console_user_edit
from users.views_system import dashboard as system_dashboard

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', home, name='home'),
    path('login/', user_login, name='login'),
    path('register/', user_register, name='register'),
    path('verify-email/<str:uidb64>/<str:token>/', verify_email, name='verify_email'),
    path('logout/', user_logout, name='logout'),
    
    # ==============================================
    # 🧑‍🎓 普通学生端 - 前缀: /student/
    # 活动浏览、报名、社团申请 - 所有登录用户均可访问
    # ==============================================
    path('student/activities/', student_activity_list, name='student_activity_list'),
    path('student/activities/<int:pk>/', student_activity_detail, name='student_activity_detail'),
    path('student/activities/<int:pk>/join/', student_activity_join, name='student_activity_join'),
    path('student/activities/<int:pk>/cancel/', student_activity_cancel_join, name='student_activity_cancel_join'),
    path('student/activities/<int:pk>/count/', student_activity_count, name='student_activity_count'),
    path('student/my-activities/', student_my_activities, name='student_my_activities'),
    path('student/orgs/', student_org_list, name='student_org_list'),
    path('student/orgs/<int:pk>/', student_org_detail, name='student_org_detail'),
    path('student/orgs/<int:pk>/apply/', student_org_apply, name='student_org_apply'),
    path('student/orgs/<int:pk>/leave/', student_org_leave, name='student_org_leave'),
    path('student/my-applications/', student_my_applications, name='student_my_applications'),
    path('student/budgets/apply/', budget_apply, name='budget_apply'),
    path('student/budgets/', budget_list, name='budget_list'),
    path('student/budgets/export/', budget_export, name='budget_export'),

    # ==============================================
    # 👨‍🏫 教师端 - 前缀: /teacher/
    # ✅ 完全独立模板！没有任何申请/报名入口！
    # ==============================================
    path('teacher/orgs/', teacher_org_list, name='teacher_org_list'),
    path('teacher/orgs/<int:pk>/', teacher_org_detail, name='teacher_org_detail'),
    path('teacher/activities/', teacher_activity_list, name='teacher_activity_list'),
    path('teacher/activities/<int:pk>/', teacher_activity_detail, name='teacher_activity_detail'),

    # ==============================================
    # 👔 管理员控制台 - 前缀: /console/
    # ===== 管理员后台 =====
    path('console/', console_home, name='console_home'),
    path('console/approval-pending/', console_approval_pending, name='console_approval_pending'),
    path('console/activities/', console_activity_list, name='console_activity_list'),
    path('console/activities/create/', console_activity_create, name='console_activity_create'),
    path('console/activities/<int:pk>/approve/', console_activity_approve, name='console_activity_approve'),
    path('console/activities/<int:pk>/reject/', console_activity_reject, name='console_activity_reject'),
    path('console/budgets/<int:pk>/approve/', console_budget_approve, name='console_budget_approve'),
    path('console/budgets/<int:pk>/reject/', console_budget_reject, name='console_budget_reject'),
    path('console/budgets/<int:pk>/fund/', console_budget_fund, name='console_budget_fund'),
    path('console/budgets/<int:pk>/reimburse/', console_budget_reimburse, name='console_budget_reimburse'),
    path('console/budgets/', console_budget_list, name='console_budget_list'),
    path('console/budgets/export/', console_budget_export, name='console_budget_export'),
    path('console/orgs/', console_org_list, name='console_org_list'),
    path('console/orgs/applications/', console_org_applications, name='console_org_applications'),
    path('console/orgs/applications/<int:pk>/approve/', console_org_application_approve, name='console_org_application_approve'),
    path('console/orgs/applications/<int:pk>/reject/', console_org_application_reject, name='console_org_application_reject'),
    path('console/orgs/<int:org_id>/members/', console_org_members, name='console_org_members'),
    path('console/orgs/<int:org_id>/members/add/', console_org_member_add, name='console_org_member_add'),
    path('console/orgs/<int:org_id>/members/<int:member_id>/remove/', console_org_member_remove, name='console_org_member_remove'),
    path('console/orgs/<int:org_id>/members/<int:member_id>/set-position/', console_org_member_set_position, name='console_org_member_set_position'),
    path('console/orgs/<int:org_id>/depts/<int:dept_id>/set-director/', console_dept_set_director, name='console_dept_set_director'),
    path('console/orgs/<int:org_id>/members/<int:member_id>/set-dept/', console_member_set_dept, name='console_member_set_dept'),
    path('console/users/', console_user_list, name='console_user_list'),
    path('console/users/<int:pk>/edit/', console_user_edit, name='console_user_edit'),
    path('profile/', profile, name='profile'),
    
    # ==============================================
    # 🖥️ 系统管理 - 前缀: /system/
    # ==============================================
    path('system/dashboard/', system_dashboard, name='system_dashboard'),
]
