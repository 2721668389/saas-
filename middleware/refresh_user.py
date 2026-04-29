"""
用户信息刷新中间件

解决Django原生bug：修改用户角色后，已登录用户的session里还是旧角色！

技术原理：
    Django默认登录后把用户信息序列化存在session里
    管理员改了数据库，用户没退出重登就永远用的是旧角色

这个中间件做的事：
    每次请求，强制从数据库重新读取用户数据
    确保权限、角色永远是最新的
"""

from django.contrib.auth import get_user


class RefreshUserMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        """
        每次请求进来都刷新用户信息
        """
        if hasattr(request, 'session'):
            # 强制清空所有缓存
            if hasattr(request, '_cached_user'):
                delattr(request, '_cached_user')
            
            # 强制立即从数据库取最新的用户信息
            # 100%确保角色变更立即生效
            request.user = get_user(request)
            
            # 🔴 最关键：清空关联对象的缓存！
            # Django的外键关联是惰性加载的，有自己的缓存
            # 不改这里，org改了永远不刷新！
            if hasattr(request.user, '_org_cache'):
                delattr(request.user, '_org_cache')
            if hasattr(request.user, '_school_cache'):
                delattr(request.user, '_school_cache')

        return self.get_response(request)
