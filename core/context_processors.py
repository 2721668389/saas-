"""
上下文处理器 - 给所有模板注入全局变量
"""

from core.permissions import ROLE_LEVEL


def inject_user_level(request):
    """
    给所有模板注入 user_level 和 pending_count
    
    这样 base.html 里 {% if user_level >= 3 %} 就能用了
    不用每个视图都传这两个变量
    """
    if not hasattr(request, 'user') or not request.user.is_authenticated:
        return {}
    
    user_level = ROLE_LEVEL.get(request.user.role, 0)
    
    return {
        'user_level': user_level,
    }
