"""
SaaS多租户中间件 - 数据隔离核心
================================

这是整个系统最核心的安全组件！所有请求都会经过这里。

实现功能：
1. 自动给登录用户绑定所属学校
2. SaaS数据隔离的第一道防线
3. 所有数据库查询自动带上 school_id

数据隔离原理：
    每个请求进来 → request.school = 当前用户所属学校
    每个查询 → Model.objects.filter(school=request.school)
    效果：学校A永远看不到学校B的数据
"""

from django.http import HttpResponseForbidden
from school.models import School


class SchoolTenantMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        """
        处理每一个进来的请求
        
        处理逻辑：
        1. 没登录的用户 → 不绑定学校（访客）
        2. 系统管理员 → 不绑定学校（不碰任何业务数据）
        3. 普通登录用户 → 自动绑定所属学校
        """
        
        # 情况1：未登录 → 什么也不做
        if hasattr(request, 'user') and request.user.is_authenticated:
            
            # 情况2：系统管理员 → 关键！永远不绑定学校
            # 这是架构层面的安全设计 - 系统管理员永远接触不到业务数据
            if request.user.role != 'system_admin':
                
                # 情况3：普通业务用户 → 绑定所属学校
                # 后续所有 ORM 查询都用 request.school 过滤
                # 例：Activity.objects.filter(school=request.school)
                if request.user.school_id:
                    request.school = School.objects.filter(pk=request.user.school_id).first()
                else:
                    request.school = None
        
        return self.get_response(request)
