"""
用户中心 - 数据模型
====================

核心模型：User
这是整个系统的权限基石，所有角色都从这里衍生。

设计亮点：
1. 用邮箱登录，不用用户名（企业级系统标准）
2. role字段统一管理所有角色
3. school_id实现SaaS数据隔离

角色大全（按权限从高到低）：
    system_admin     → 系统管理员（运维，不碰业务）
    school_admin     → 校级管理员（校团委，最高业务权限）
    college_admin    → 院级管理员（院团委，本院审批）
    president        → 社团社长（社团最高决策）
    vice_president   → 副社长
    director         → 部门部长（初审）
    vice_director    → 副部长
    teacher          → 指导老师
    member           → 社团成员
    student          → 普通学生（默认）
"""

from django.db import models
from django.contrib.auth.models import AbstractUser


class User(AbstractUser):
    """
    系统用户模型 - 所有人都是 User，只是 role 不同
    
    继承自Django自带的AbstractUser，拥有所有标准用户功能：
    - 登录、登出、密码重置
    - is_active 账号启用/禁用
    - 等等...
    
    我们只加了3个SaaS业务字段：
    """
    
    # ==============================================
    # 角色字段 - 权限体系核心
    # ==============================================
    ROLE_CHOICES = (
        ('system_admin', '系统管理员'),
        ('school_admin', '校级管理员'),
        ('college_admin', '院级管理员'),
        ('president', '社长'),
        ('vice_president', '副社长'),
        ('director', '部长'),
        ('vice_director', '副部长'),
        ('teacher', '指导老师'),
        ('member', '社团成员'),
        ('student', '普通学生'),
    )
    
    role = models.CharField(
        max_length=20, 
        choices=ROLE_CHOICES, 
        default='student',
        verbose_name="角色"
    )
    """
    此字段决定一切权限！
    装饰器 @role_required 读的就是这个字段
    """
    
    # ==============================================
    # SaaS多租户字段 - 数据隔离核心
    # ==============================================
    school = models.ForeignKey(
        'school.School', 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True,
        verbose_name="所属学校"
    )
    """
    此字段实现SaaS数据隔离！
    中间件自动设置 request.school = user.school
    所有查询都带上这个条件
    """
    
    college = models.ForeignKey(
        'school.College', 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True,
        verbose_name="所属学院"
    )
    
    org = models.ForeignKey(
        'orgs.Org', 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True,
        verbose_name="所属社团",
        related_name="users"
    )
    
    # ==============================================
    # 账号状态字段 - 防垃圾注册核心
    # ==============================================
    is_verified = models.BooleanField(
        default=False,
        verbose_name="邮箱已验证"
    )
    """
    邮箱验证状态：
    True = 用户点击了邮件里的验证链接
    False = 还没验证 / 邮箱是假的
    """
    
    hobbies = models.CharField(
        max_length=500,
        default='',
        blank=True,
        verbose_name="兴趣爱好标签"
    )
    """
    🎯 个性化推荐核心字段
    用逗号分隔，如：篮球,音乐,编程,摄影
    基于这个标签 + 参加的活动历史 = 推荐活动/社团
    """
    
    # ==============================================
    # Django 认证配置
    # ==============================================
    USERNAME_FIELD = 'email'
    """🔧 关键配置：用 EMAIL 登录，不是用户名！"""
    
    REQUIRED_FIELDS = ['username']
    """创建超级用户时需要填的字段（email已经是必填了）"""
    
    email = models.EmailField(
        unique=True, 
        verbose_name="邮箱地址"
    )
    
    class Meta:
        verbose_name = "用户"
        verbose_name_plural = verbose_name
    
    def __str__(self):
        return f"{self.get_role_display()} - {self.email}"
    
    @property
    def role_level(self):
        """
        快捷获取用户的权限等级数字
        
        用法：
            if request.user.role_level >= 2:
                # 可以做社长级别的操作
        """
        from core.permissions import ROLE_LEVEL
        return ROLE_LEVEL.get(self.role, 0)
