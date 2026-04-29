"""
🏛️ 数据一致性核心机制 - Django Signals

架构设计说明：
=============

问题场景：
    系统有两套权限体系，两者必须100%一致，否则出现bug：
    1. User表:  全局角色 + 所属社团  → 决定菜单权限
    2. Member表: 社团内的职位记录     → 计算社团人数

屎山陷阱：
    ❌ 在每个视图里手动写同步代码（3个视图 = 3份重复逻辑）
    ❌ 以后加新入口忘写 = 数据不一致
    ❌ 修改同步逻辑要找N个文件

本文件解决方案：
    ✅ 全局监听 User.save() 信号
    ✅ 任何地方改 User.role/org 都自动触发
    ✅ 一处写好，终身生效
    ✅ 改逻辑只需要改这一个地方

覆盖所有场景：
    1. 管理员后台修改用户权限
    2. 社长手动添加新成员
    3. 审批通过学生的社团申请
    4. 以后新增任何入口...
"""
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.db import transaction
from users.models import User
from orgs.models import Member


@receiver(post_save, sender=User)
@transaction.atomic
def sync_user_role_to_member(sender, instance, created, **kwargs):
    """
    【单一真相源】User表是权威，Member表是User表的视图
    
    执行规则（原子操作）：
    ┌─────────────────────────────────────────────┐
    │ User.org = None                             │
    │    → 从所有社团中移出，清理Member记录        │
    ├─────────────────────────────────────────────┤
    │ User.org 已设置                             │
    │    → 在该社团Member表中创建/更新条目        │
    │    → User.role 自动映射到 position          │
    │    → president   → position='president'     │
    │    → director    → position='director'      │
    │    → 其他角色    → position='member'        │
    └─────────────────────────────────────────────┘
    
    注意：本函数永远不应该被手动调用！Django自动触发！
    """
    user = instance
    
    # 规则1：清除社团 = 移出所有社团成员
    if not user.org_id:
        Member.objects.filter(user=user).delete()
        return
    
    # 规则2：设置社团 = 确保成员表一致
    org = user.org
    
    # 角色 → 职位 映射表
    ROLE_TO_POSITION = {
        'president': 'president',
        'vice_president': 'vice_president',
        'director': 'director',
        'vice_director': 'vice_director',
        'member': 'member',
    }
    position = ROLE_TO_POSITION.get(user.role, 'member')
    
    # 原子操作：不存在则创建，已存在则更新职位
    Member.objects.update_or_create(
        org=org,
        user=user,
        school=user.school,
        defaults={'position': position}
    )
