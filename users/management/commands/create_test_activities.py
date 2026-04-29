"""
一键创建审批通过的测试活动
================================

用法：
    python manage.py create_test_activities
    
执行后创建3个已通过审批的活动，学生可以直接报名
"""

from django.core.management.base import BaseCommand
from django.utils import timezone
from datetime import timedelta
from school.models import School
from orgs.models import Org
from activity.models import Activity


class Command(BaseCommand):
    help = '创建审批通过的测试活动，供学生报名测试'
    
    def handle(self, *args, **options):
        school = School.objects.first()
        
        # 找几个社团
        orgs = list(Org.objects.all()[:3])
        
        if not orgs:
            self.stdout.write(self.style.ERROR("请先运行 create_test_orgs 创建社团"))
            return
        
        activities_data = [
            {
                'title': '人工智能入门讲座',
                'description': '邀请业内资深专家讲解AI发展趋势和入门学习路径，适合零基础同学。\n\n内容包括：\n1. 机器学习基础概念\n2. Python机器学习库入门\n3. 实战项目演示',
                'level': 'college',
                'location': '计算机学院报告厅',
                'max_join': 100,
            },
            {
                'title': '校园编程马拉松',
                'description': '48小时极限编程挑战！组队完成项目，赢取丰厚奖品。\n面向全校所有专业同学，无论技术水平都可以参与。',
                'level': 'school',
                'location': '大学生活动中心',
                'max_join': 60,
            },
            {
                'title': '读书分享会 - 《百年孤独》',
                'description': '让我们一起走进马尔克斯的魔幻现实主义世界，分享读书心得，结交志同道合的朋友。\n\n现场提供免费茶点。',
                'level': 'org',
                'location': '文学院会议室',
                'max_join': 30,
            },
        ]
        
        now = timezone.now()
        
        for i, data in enumerate(activities_data):
            # 找一个社团（循环使用）
            org = orgs[i % len(orgs)]
            
            activity, created = Activity.objects.get_or_create(
                school=school,
                org=org,
                title=data['title'],
                defaults={
                    'description': data['description'],
                    'level': data['level'],
                    'location': data['location'],
                    'max_join': data['max_join'],
                    'start_time': now + timedelta(days=i+7, hours=14),
                    'end_time': now + timedelta(days=i+7, hours=17),
                    'status': 'approved',  # 直接设为通过审批
                }
            )
            
            if created:
                self.stdout.write(f"✅ 创建活动: {activity.title} ({org.name})")
            else:
                self.stdout.write(f"⏭️  已存在: {activity.title}")
        
        self.stdout.write("")
        self.stdout.write("=" * 60)
        self.stdout.write("🎯 测试活动创建完成！")
        self.stdout.write("=" * 60)
        self.stdout.write("")
        self.stdout.write("👉 现在登录测试学生账号：")
        self.stdout.write("   student@example.com / admin123")
        self.stdout.write("")
        self.stdout.write("访问 /hall/ 就可以看到活动大厅，报名活动！")
