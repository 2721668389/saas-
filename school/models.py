from django.db import models
from core.models import BaseModel, SchoolTenantMixin  # 这行补上！修复报错

# 学校模型：顶级组织，不继承租户Mixin
class School(BaseModel):
    name = models.CharField(max_length=100, verbose_name="学校名称")
    code = models.CharField(max_length=20, unique=True, verbose_name="学校编码")
    is_allow_statistics = models.BooleanField(default=True, verbose_name="允许上报脱敏统计数据")

    def __str__(self):
        return self.name

    class Meta:
        verbose_name = "学校"
        verbose_name_plural = "学校管理"

# 学院模型：继承租户Mixin
class College(SchoolTenantMixin):
    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name="colleges")
    name = models.CharField(max_length=100, verbose_name="学院名称")
    code = models.CharField(max_length=20, verbose_name="学院编码")

    def __str__(self):
        return f"{self.school.name}-{self.name}"

    class Meta:
        unique_together = ('school', 'code')
        verbose_name = "学院"
        verbose_name_plural = "学院管理"