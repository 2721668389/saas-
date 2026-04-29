import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'mysaas.settings')
django.setup()

from users.models import User
from django.contrib.auth.hashers import make_password

if not User.objects.filter(email='it_admin@example.com').exists():
    user = User.objects.create(
        email='it_admin@example.com',
        username='机房系统管理员',
        role='system_admin',
        password=make_password('admin123'),
        is_superuser=True,
        is_staff=True,
        is_active=True
    )
    print(f'✅ 创建成功: {user.email}')
else:
    print('ℹ️  已存在: it_admin@example.com')

print("")
print("=" * 70)
print("📋 完整管理员体系：")
print("=" * 70)
print("")
print("  👨‍💻 system_admin  = 机房/信息中心老师")
print("        it_admin@example.com")
print("        └── 管系统，管用户，管配置，不参与具体业务审批")
print("")
print("  👨‍🏫 school_admin = 校级团委老师")
print("        school_admin@example.com")
print("        └── 管活动终审，管校级团委招新审批")
print("")
print("  👨‍🏫 college_admin = 院级团委老师")
print("        college_admin@example.com")
print("        └── 管本院活动终审，管本院团委招新审批")
print("")
print("=" * 70)
