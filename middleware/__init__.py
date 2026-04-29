"""
中间件扩展点
============

以后加中间件在这里导出即可：

from .audit import AuditLogMiddleware
from .rate_limit import RateLimitMiddleware
from .maintenance import MaintenanceModeMiddleware

__all__ = [
    'SchoolTenantMiddleware',
    'RefreshUserMiddleware',
    'AuditLogMiddleware',
    'RateLimitMiddleware',
    'MaintenanceModeMiddleware',
]
"""

from .tenant_middleware import SchoolTenantMiddleware
from .refresh_user import RefreshUserMiddleware

__all__ = ['SchoolTenantMiddleware', 'RefreshUserMiddleware']
