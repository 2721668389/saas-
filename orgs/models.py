"""
社团管理模块 - 数据模型
========================

组织架构三层：
    School (学校)
        ↓
    College (学院)
        ↓
    Org (社团)
        ↓
    Department (部门) → Member (成员)

每个社团都是独立的自治单元：
    社长 → 部门部长 → 部员
"""

from django.db import models
from core.models import SchoolTenantMixin


class Org(SchoolTenantMixin):
    """
    社团主表
    
    每个社团有且只有一个社长
    社长是社团最高决策者
    """
    
    CATEGORY_CHOICES = (
        ('academic', '学术科技类'),
        ('art', '文化艺术类'),
        ('sports', '体育竞技类'),
        ('volunteer', '公益志愿类'),
        ('other', '其他'),
    )
    
    ORG_LEVEL_CHOICES = (
        ('college', '院级社团'),
        ('school', '校级社团'),
    )
    
    org_level = models.CharField(
        max_length=20,
        choices=ORG_LEVEL_CHOICES,
        default='college',
        verbose_name="社团级别"
    )
    
    is_tuanwei = models.BooleanField(
        default=False,
        verbose_name="是否为团委社团"
    )
    
    college = models.ForeignKey(
        'school.College', 
        on_delete=models.CASCADE,
        related_name="orgs",
        verbose_name="挂靠学院"
    )
    
    name = models.CharField(max_length=100, verbose_name="社团名称")
    category = models.CharField(
        max_length=20, 
        choices=CATEGORY_CHOICES,
        verbose_name="社团类型"
    )
    description = models.TextField(blank=True, verbose_name="社团简介")
    
    president = models.ForeignKey(
        'users.User',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="president_of",
        verbose_name="社长"
    )
    
    teacher = models.ForeignKey(
        'users.User',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="teacher_of",
        verbose_name="指导老师"
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    is_active = models.BooleanField(default=True, verbose_name="是否活跃")
    
    class Meta:
        verbose_name = "社团"
        verbose_name_plural = verbose_name
    
    def __str__(self):
        return self.name


class Department(SchoolTenantMixin):
    """
    社团部门
    
    每个社团有多个部门（如：宣传部、文艺部、外联部等）
    每个部门有一个部长
    部长是招新和活动的实际执行者
    """
    
    org = models.ForeignKey(
        Org, 
        on_delete=models.CASCADE,
        related_name="departments",
        verbose_name="所属社团"
    )
    
    name = models.CharField(max_length=100, verbose_name="部门名称")
    description = models.TextField(blank=True, verbose_name="部门职责")
    
    director = models.ForeignKey(
        'users.User',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="director_of",
        verbose_name="部长"
    )
    
    class Meta:
        verbose_name = "部门"
        verbose_name_plural = verbose_name
    
    def __str__(self):
        return f"{self.org.name} - {self.name}"


class Member(SchoolTenantMixin):
    """
    ✅ 社团成员表 - 正确的双轨制架构
    
    【普通社员】→ 只在本表有记录！
        user.org = None
        user.role = 'student'
        Member表 = 有记录
    
    【社团干部】(社长/部长等) → 两边都有记录！
        user.org = 所属社团
        user.role = president/director...
        Member表 = 有记录
    
    本表是所有成员的唯一真相源！
    """
    
    POSITION_CHOICES = (
        ('president', '社长'),
        ('vice_president', '副社长'),
        ('director', '部长'),
        ('vice_director', '副部长'),
        ('member', '普通成员'),
    )
    
    org = models.ForeignKey(
        Org, 
        on_delete=models.CASCADE,
        related_name="members",
        verbose_name="所属社团"
    )
    
    department = models.ForeignKey(
        Department,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="members",
        verbose_name="所属部门"
    )
    
    user = models.ForeignKey(
        'users.User',
        on_delete=models.CASCADE,
        related_name="org_memberships",
        verbose_name="用户"
    )
    
    position = models.CharField(
        max_length=20,
        choices=POSITION_CHOICES,
        default='member',
        verbose_name="职位"
    )
    
    join_date = models.DateTimeField(auto_now_add=True, verbose_name="加入时间")
    
    class Meta:
        verbose_name = "社团成员"
        verbose_name_plural = verbose_name
    
    def __str__(self):
        return f"{self.org.name} - {self.user.email}"


class OrgApplication(SchoolTenantMixin):
    """
    社团申请工作流 - 统一处理入社/退社
    
    一张表搞定两种申请，通过 application_type 区分
    
    申请类型：
        'join'  = 申请加入
        'leave' = 申请退出
    
    完整工作流：
    ┌─────────────────────────────────────────────┐
    │ 加入流程：                                   │
    │ 1. 学生申请加入 → 待审批                     │
    │ 2. 通过 → 自动加入Member表                   │
    ├─────────────────────────────────────────────┤
    │ 退出流程：                                   │
    │ 1. 社员申请退出 → 待审批                     │
    │ 2. 通过 → 自动退出Member表                   │
    └─────────────────────────────────────────────┘
    """
    
    TYPE_CHOICES = (
        ('join', '申请加入'),
        ('leave', '申请退出'),
    )
    
    STATUS_CHOICES = (
        ('pending', '待审批'),
        ('approved', '已通过'),
        ('rejected', '已拒绝'),
    )
    
    application_type = models.CharField(
        max_length=10,
        choices=TYPE_CHOICES,
        default='join',
        verbose_name="申请类型"
    )
    
    org = models.ForeignKey(
        Org, 
        on_delete=models.CASCADE,
        related_name="applications",
        verbose_name="申请社团"
    )
    
    user = models.ForeignKey(
        'users.User',
        on_delete=models.CASCADE,
        related_name="org_applications",
        verbose_name="申请人"
    )
    
    reason = models.TextField(verbose_name="申请理由")
    
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='pending',
        verbose_name="审批状态"
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    handled_at = models.DateTimeField(null=True, blank=True)
    handled_by = models.ForeignKey(
        'users.User',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="handled_applications",
        verbose_name="审批人"
    )
    
    class Meta:
        verbose_name = "社团加入申请"
        verbose_name_plural = verbose_name
    
    def __str__(self):
        return f"{self.user.email} → {self.org.name}"


class Budget(SchoolTenantMixin):
    """
    ✅ 真实高校社团经费管理完整模型
    
    高校经费管理标准四阶段：
    ┌─────────────┐    ┌─────────────┐    ┌─────────────┐    ┌─────────────┐
    │  预算申请   │ →  │  多级审批   │ →  │  经费到账   │ →  │  报销核销   │
    └─────────────┘    └─────────────┘    └─────────────┘    └─────────────┘
    
    每一步都留痕，可追溯、可审计、可导出
    """
    
    STATUS_CHOICES = (
        ('pending_college', '待院级审批'),
        ('pending_school', '待校级审批'),
        ('approved', '审批通过'),
        ('funded', '经费已到账'),
        ('reimbursed', '已报销核销'),
        ('rejected', '已拒绝'),
    )
    
    EXPENSE_TYPE_CHOICES = (
        ('activity', '活动经费'),
        ('equipment', '设备采购'),
        ('venue', '场地租赁'),
        ('prize', '奖品礼品'),
        ('other', '其他支出'),
    )
    
    org = models.ForeignKey(
        Org, 
        on_delete=models.CASCADE,
        related_name="budgets",
        verbose_name="申请社团"
    )
    
    applicant = models.ForeignKey(
        'users.User',
        on_delete=models.CASCADE,
        related_name="budget_applications",
        verbose_name="申请人"
    )
    
    activity = models.ForeignKey(
        'activity.Activity',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="budgets",
        verbose_name="关联活动"
    )
    
    title = models.CharField(max_length=200, verbose_name="经费用途")
    expense_type = models.CharField(
        max_length=20,
        choices=EXPENSE_TYPE_CHOICES,
        verbose_name="支出类型"
    )
    
    amount = models.DecimalField(
        max_digits=10, 
        decimal_places=2,
        verbose_name="申请金额"
    )
    
    actual_amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
        verbose_name="实际报销金额"
    )
    
    funded_amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
        verbose_name="实际到账金额"
    )
    
    budget_details = models.JSONField(
        default=list,
        verbose_name="预算明细"
    )
    
    description = models.TextField(verbose_name="详细说明")
    
    attachment = models.FileField(
        upload_to='budgets/applications/',
        null=True,
        blank=True,
        verbose_name="申请附件（活动方案/报价单）"
    )
    
    invoice = models.FileField(
        upload_to='budgets/invoices/',
        null=True,
        blank=True,
        verbose_name="发票凭证"
    )
    
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='pending_1',
        verbose_name="审批状态"
    )
    
    def save(self, *args, **kwargs):
        """
        自动路由审批流
        
        提交申请时自动判断：
            校级社团 → 直接到校团委
            院级社团 → 到对应学院学工办
        """
        if not self.pk:
            if self.org.org_level == 'school':
                self.status = 'pending_school'
            else:
                self.status = 'pending_college'
        
        super().save(*args, **kwargs)
    
    class Meta:
        verbose_name = "经费审批"
        verbose_name_plural = verbose_name
        ordering = ['-created_at']
    
    created_at = models.DateTimeField(auto_now_add=True)
    funded_at = models.DateTimeField(null=True, blank=True, verbose_name="到账时间")
    reimbursed_at = models.DateTimeField(null=True, blank=True, verbose_name="报销时间")
    handled_at = models.DateTimeField(null=True, blank=True)
    handled_by = models.ForeignKey(
        'users.User',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="handled_budgets",
        verbose_name="审批人"
    )
    funded_by = models.ForeignKey(
        'users.User',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="funded_budgets",
        verbose_name="打款人"
    )
    reimbursed_by = models.ForeignKey(
        'users.User',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="reimbursed_budgets",
        verbose_name="核销人"
    )
    comment = models.TextField(blank=True, verbose_name="审批意见")
    reimburse_comment = models.TextField(blank=True, verbose_name="核销意见")


"""
⚠️  Member类定义已删除重复！
    唯一正确定义在 Line 135
"""
