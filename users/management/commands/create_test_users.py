"""
一键创建所有测试用户
======================

用法：
    python manage.py create_test_users
    
执行后自动创建：
    🔥 Django超级用户 - 能看到一切，初始化系统
        admin@example.com / admin123
        
    👨‍💼 系统管理员 - 只能看系统配置，看不见业务数据
        system@example.com / admin123
        
    📍 校级管理员 - 学校最高业务权限
        school@example.com / admin123
        
    🏢 院级管理员
        college@example.com / admin123
        
    🎩 社团社长 - 社团最高决策
        president@example.com / admin123
        
    📋 部门部长 - 初审权限
        director@example.com / admin123
        
    👨‍🎓 普通学生
        student@example.com / admin123

创建好之后，用不同账号登录，对比左边导航栏能看到的东西！
"""

from django.core.management.base import BaseCommand
from users.models import User
from school.models import School, College


class Command(BaseCommand):
    help = '一键创建所有测试用户，用于测试审批流和权限'
    
    def handle(self, *args, **options):
        # 先创建测试学校
        school, _ = School.objects.get_or_create(
            name='测试大学',
            code='TEST001'
        )
        self.stdout.write(f"✅ 创建学校：{school.name}")
        
        # 创建测试学院
        college, _ = College.objects.get_or_create(
            school=school,
            name='计算机学院',
            code='CS'
        )
        self.stdout.write(f"✅ 创建学院：{college.name}")
        
        # 用户列表
        users = [
            {
                'email': 'admin@example.com',
                'username': 'admin',
                'role': 'student',
                'is_superuser': True,
                'is_staff': True,
                'school': None,
                'college': None,
                'desc': 'Django超级用户 - 上帝视角，看一切'
            },
            {
                'email': 'system@example.com',
                'username': 'system',
                'role': 'system_admin',
                'is_superuser': False,
                'is_staff': True,
                'school': None,
                'college': None,
                'desc': '系统管理员 - 看不见业务数据'
            },
            {
                'email': 'school@example.com',
                'username': 'school_admin',
                'role': 'school_admin',
                'is_superuser': False,
                'is_staff': True,
                'school': school,
                'college': None,
                'desc': '校级管理员 - 第4级审批权限'
            },
            {
                'email': 'college@example.com',
                'username': 'college_admin',
                'role': 'college_admin',
                'is_superuser': False,
                'is_staff': True,
                'school': school,
                'college': college,
                'desc': '院级管理员 - 第3级审批权限'
            },
            {
                'email': 'president@example.com',
                'username': 'president',
                'role': 'president',
                'is_superuser': False,
                'is_staff': True,
                'school': school,
                'college': college,
                'desc': '社长 - 第2级审批权限'
            },
            {
                'email': 'director@example.com',
                'username': 'director',
                'role': 'director',
                'is_superuser': False,
                'is_staff': True,
                'school': school,
                'college': college,
                'desc': '部长 - 第1级审批权限（初审）'
            },
            {
                'email': 'student@example.com',
                'username': 'student',
                'role': 'student',
                'is_superuser': False,
                'is_staff': False,
                'school': school,
                'college': college,
                'desc': '普通学生 - 无审批权限'
            },
        ]
        
        password = 'admin123'
        
        for user_data in users:
            desc = user_data.pop('desc')
            user_data.pop('college')
            
            user, created = User.objects.get_or_create(
                email=user_data['email'],
                defaults=user_data
            )
            
            if created:
                user.set_password(password)
                user.save()
                self.stdout.write(f"✅ 创建用户: {user_data['email']} / {password}")
                self.stdout.write(f"   角色: {desc}")
            else:
                self.stdout.write(f"⏭️  用户已存在: {user_data['email']}")
        
        self.stdout.write("")
        self.stdout.write("=" * 60)
        self.stdout.write("🎯 全部用户创建完成！")
        self.stdout.write("=" * 60)
        self.stdout.write("现在分别用不同账号登录，体验权限隔离效果！")
        self.stdout.write("👉 重点对比：system 账号 vs school 账号的左边菜单")
