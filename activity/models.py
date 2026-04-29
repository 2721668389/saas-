"""
活动模块 - 数据模型
====================

审批流核心逻辑就在这里！

四级审批体系（对应您的决策树）：
    第1级 → 部长初审 (level=1)
    第2级 → 社长审批 (level=2)
    第3级 → 院级审批 (level=3)
    第4级 → 校级终审 (level=4)

活动级别对应的审批流程长度：
    社团活动 → 只需要 1→2 两级
    院级活动 → 需要 1→2→3 三级
    校级活动 → 需要 1→2→3→4 四级全过
"""

from django.db import models
from django.contrib.auth import get_user_model
from core.models import SchoolTenantMixin

User = get_user_model()


class Activity(SchoolTenantMixin):
    """
    活动主表
    
    核心字段说明：
    - level: 活动级别，决定要走几级审批
    - status: 当前审批状态
    - current_approver: 该轮到谁审批了
    """
    
    LEVEL_CHOICES = (
        ('org', '社团活动'),
        ('college', '院级活动'),
        ('school', '校级活动'),
    )
    
    STATUS_CHOICES = (
        ('draft', '草稿'),
        ('pending_1', '待部长初审'),
        ('pending_2', '待社长审批'),
        ('pending_tuanwei', '待团委审批'),
        ('pending_admin', '待老师终审'),
        ('approved', '已通过'),
        ('rejected', '已驳回'),
    )
    
    LEVEL_TO_FINAL_APPROVAL = {
        'org': 2,
        'college': 3,
        'school': 4,
    }
    
    title = models.CharField(max_length=200, verbose_name="活动名称")
    description = models.TextField(verbose_name="活动描述")
    level = models.CharField(
        max_length=20, 
        choices=LEVEL_CHOICES, 
        default='org',
        verbose_name="活动级别"
    )
    status = models.CharField(
        max_length=20, 
        choices=STATUS_CHOICES, 
        default='draft',
        verbose_name="审批状态"
    )
    current_approver_level = models.IntegerField(
        default=1,
        verbose_name="当前审批级别"
    )
    submitter = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name="submitted_activities",
        verbose_name="提交人"
    )
    rejected_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="rejected_activities",
        verbose_name="驳回人"
    )
    reject_reason = models.TextField(blank=True, verbose_name="驳回原因")
    org = models.ForeignKey(
        'orgs.Org', 
        on_delete=models.CASCADE,
        verbose_name="所属社团"
    )
    start_time = models.DateTimeField(verbose_name="开始时间")
    end_time = models.DateTimeField(verbose_name="结束时间")
    location = models.CharField(max_length=200, verbose_name="活动地点")
    max_join = models.IntegerField(default=100, verbose_name="最大人数")
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return self.title
    
    def joined_count(self):
        return self.registrations.count()
    
    def is_user_joined(self, user):
        return self.registrations.filter(user=user).exists()
    
    def submit_for_approval(self, submitter):
        self.submitter = submitter
        self.status = 'pending_1'
        self.current_approver_level = 1
        self.save()
        ApprovalRecord.objects.create(
            activity=self,
            approver=submitter,
            action='submit',
            comment="提交活动申请"
        )
    
    def approve(self, approver, comment=""):
        """
        真实高校四级审批流：
        部长 → 社长 → 团委 → 老师管理员
        """
        ApprovalRecord.objects.create(
            activity=self,
            approver=approver,
            action='approve',
            comment=comment
        )
        
        # 状态机流转
        if self.status == 'pending_1':
            self.status = 'pending_2'
        elif self.status == 'pending_2':
            # 社长审批完，自动送对应团委审批
            self.status = 'pending_tuanwei'
        elif self.status == 'pending_tuanwei':
            # 团委审批完，自动送老师管理员终审
            self.status = 'pending_admin'
        elif self.status == 'pending_admin':
            # 老师终审，正式通过
            self.status = 'approved'
        
        self.save()
    
    def reject(self, approver, reason=""):
        self.status = 'rejected'
        self.rejected_by = approver
        self.reject_reason = reason
        self.save()
        
        ApprovalRecord.objects.create(
            activity=self,
            approver=approver,
            action='reject',
            comment=reason
        )
    
    class Meta:
        verbose_name = "活动"
        verbose_name_plural = "活动管理"
        ordering = ['-created_at']


class ActivityRegistration(SchoolTenantMixin):
    """
    活动报名记录
    
    普通学生看到活动后报名
    每个活动每个人只能报名一次
    """
    
    STATUS_CHOICES = (
        ('registered', '已报名'),
        ('attended', '已参加'),
        ('cancelled', '已取消'),
    )
    
    activity = models.ForeignKey(
        Activity,
        on_delete=models.CASCADE,
        related_name="registrations",
        verbose_name="活动"
    )
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="activity_registrations",
        verbose_name="报名人"
    )
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='registered',
        verbose_name="状态"
    )
    registered_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        unique_together = ('activity', 'user')
        verbose_name = "活动报名"
        verbose_name_plural = "活动报名管理"


class ApprovalRecord(SchoolTenantMixin):
    """
    审批历史记录
    
    每一次审批操作都留痕，不能修改，不能删除
    """
    
    ACTION_CHOICES = (
        ('submit', '提交'),
        ('approve', '通过'),
        ('reject', '驳回'),
        ('edit', '修改'),
    )
    
    activity = models.ForeignKey(
        Activity,
        on_delete=models.CASCADE,
        related_name="approval_records",
        verbose_name="活动"
    )
    approver = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        verbose_name="审批人"
    )
    action = models.CharField(
        max_length=20,
        choices=ACTION_CHOICES,
        verbose_name="操作"
    )
    comment = models.TextField(blank=True, verbose_name="审批意见")
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name = "审批记录"
        verbose_name_plural = "审批记录"
        ordering = ['-created_at']


from core.permissions import ROLE_LEVEL
