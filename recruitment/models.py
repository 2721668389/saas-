from django.db import models
from core.models import SchoolTenantMixin
from orgs.models import Org, Department
from users.models import User

class Recruitment(SchoolTenantMixin):
    org = models.ForeignKey(Org, on_delete=models.CASCADE)
    title = models.CharField(max_length=200)
    content = models.TextField()
    start_time = models.DateTimeField()
    end_time = models.DateTimeField()
    is_published = models.BooleanField(default=False)

    total_sign_up = models.IntegerField(default=0, verbose_name="总报名人数（脱敏）")
    total_admitted = models.IntegerField(default=0, verbose_name="总录取人数（脱敏）")

    class Meta:
        verbose_name = "招新"

class Application(SchoolTenantMixin):
    recruitment = models.ForeignKey(Recruitment, on_delete=models.CASCADE)
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    status = models.CharField(max_length=20, choices=(
        ('pending','待初审'),('director_reviewed','部长已审'),('president_approved','社长已批')
    ), default='pending')

    class Meta:
        unique_together = ('recruitment', 'user')
        verbose_name = "报名"
