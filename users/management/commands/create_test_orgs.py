"""
一键创建测试数据，演示权限隔离效果
======================================

用法：
    python manage.py create_test_orgs

执行后创建：
    🏢 计算机学院（院级管理员college@example.com所属学院）：
        - 计算机协会
        - 人工智能协会
    
    🎨 文学院：
        - 文学社
        - 话剧社
    
然后分别登录：
    school@example.com  → 看到 4 个社团
    college@example.com → 只看到 2 个社团（计算机学院的）
"""

from django.core.management.base import BaseCommand
from school.models import School, College
from orgs.models import Org


class Command(BaseCommand):
    help = '创建测试社团，演示校级和院级的权限隔离'
    
    def handle(self, *args, **options):
        school = School.objects.first()
        
        # 计算机学院
        cs_college = College.objects.get(name='计算机学院')
        
        # 文学院
        arts_college, _ = College.objects.get_or_create(
            school=school,
            name='文学院',
            code='ARTS'
        )
        
        orgs = [
            {'name': '计算机协会', 'college': cs_college, 'category': 'tech'},
            {'name': '人工智能协会', 'college': cs_college, 'category': 'tech'},
            {'name': '文学社', 'college': arts_college, 'category': 'art'},
            {'name': '话剧社', 'college': arts_college, 'category': 'art'},
        ]
        
        for org_data in orgs:
            org, created = Org.objects.get_or_create(
                school=school,
                name=org_data['name'],
                defaults={
                    'college': org_data['college'],
                    'category': org_data['category']
                }
            )
            
            if created:
                self.stdout.write(f"✅ 创建社团：{org.name} ({org.college.name})")
            else:
                self.stdout.write(f"⏭️  已存在：{org.name}")
        
        self.stdout.write("")
        self.stdout.write("=" * 60)
        self.stdout.write("🎯 测试数据创建完成！")
        self.stdout.write("=" * 60)
        self.stdout.write("")
        self.stdout.write("👉 现在分别登录验证：")
        self.stdout.write("")
        self.stdout.write("  school@example.com (校级)  → 社团列表 = 4 个")
        self.stdout.write("     计算机协会、人工智能协会、文学社、话剧社")
        self.stdout.write("")
        self.stdout.write("  college@example.com (院级) → 社团列表 = 2 个")
        self.stdout.write("     计算机协会、人工智能协会")
        self.stdout.write("")
        self.stdout.write("🔥 完美的数据级权限隔离！")
