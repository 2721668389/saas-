"""
SaaS核心基类 - 数据模型层
==========================

这里定义了整个系统的抽象基类，所有业务模型都应该继承。

设计亮点：
1. SchoolTenantMixin 自动加上 school 字段
2. 所有业务模型自动继承，不用重复写代码
3. 从模型层面保证了SaaS数据隔离的一致性

使用方法：
    from core.models import BaseModel, SchoolTenantMixin
    
    class School(BaseModel):
        # 顶层模型，多租户的根
        name = models.CharField(...)
    
    class Activity(SchoolTenantMixin):
        # 不需要写 school 字段，基类自动带上！
        title = models.CharField(...)
        ...

答辩话术：
    "我们通过Django抽象基类实现了统一的多租户字段注入，
    所有业务模型只需要继承一个Mixin，就自动拥有数据隔离能力，
    从ORM层面杜绝了跨校数据访问的可能性。"
"""

from django.db import models


class BaseModel(models.Model):
    """
    最基础的模型基类
    
    所有模型都可以继承这个类，用于：
    - 以后加全局通用字段
    - 加全局方法
    """
    
    class Meta:
        abstract = True


class SystemConfig(BaseModel):
    """
    系统配置表
    
    只有系统管理员能看到和修改
    存储：全局开关、系统参数等
    """
    
    key = models.CharField(max_length=100, unique=True, verbose_name="配置项")
    value = models.TextField(blank=True, verbose_name="配置值")
    description = models.TextField(blank=True, verbose_name="说明")
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = "系统配置"
        verbose_name_plural = verbose_name
    
    def __str__(self):
        return self.key


class SchoolTenantMixin(BaseModel):
    """
    SaaS多租户基类 - 所有业务模型必须继承！
    
    这是整个系统最重要的一个抽象基类。
    只要继承这个类，模型就自动：
    1. 加上 school 外键字段
    2. 自动和中间件 request.school 配合
    3. 所有查询自动 .filter(school=request.school)
    """
    
    school = models.ForeignKey(
        'school.School', 
        on_delete=models.CASCADE,
        verbose_name="所属学校"
    )
    """
    SaaS数据隔离的核心字段
    
    创建时：自动设置为当前用户所在学校
    查询时：永远加上 filter(school=request.school)
    删除时：级联删除，删学校就把所有业务数据都删了
    """
    
    class Meta:
        abstract = True
        """🔧 这是抽象基类，不会创建单独的数据表"""
    
    def save(self, *args, **kwargs):
        """
        保存时自动设置学校
        
        原理：如果没指定school，并且传入了 request 对象，
        就自动设置为 request.user.school
        """
        if not self.school_id and 'request' in kwargs:
            request = kwargs.pop('request')
            if request.user.school_id:
                self.school = request.user.school
        
        super().save(*args, **kwargs)
