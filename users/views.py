"""
用户中心 - 视图层
==================

用户登录、注册、仪表盘等核心视图
"""

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout, update_session_auth_hash
from django.contrib import messages
from .models import User
from core.permissions import role_required
from orgs.models import Org


def user_login(request):
    """
    用户登录页
    
    🔴 重要提醒：用邮箱登录，不是用户名！
    因为 User.USERNAME_FIELD = 'email'
    """
    if request.user.is_authenticated:
        # 根据角色自动跳转
        if request.user.role == 'student':
            return redirect('student_my_activities')
        elif request.user.role == 'system_admin':
            return redirect('system_dashboard')
        else:
            return redirect('console_home')
    
    if request.method == 'POST':
        email = request.POST.get('username')  # 表单里的name是username，但存的是邮箱
        password = request.POST.get('password')
        
        from django.conf import settings
        
        # Django的authenticate自动用email校验（因为USERNAME_FIELD = 'email'）
        user = authenticate(request, username=email, password=password)
        
        if user is not None:
            # 如果开启了邮箱验证，就检查验证状态
            if settings.REQUIRE_EMAIL_VERIFICATION and not user.is_verified:
                messages.error(request, '请先点击邮件中的验证链接激活账号')
                return render(request, 'auth/login.html')
            
            login(request, user)
            
            # 记住我：勾选了就保存2周，没勾选就是关闭浏览器失效
            if request.POST.get('remember_me'):
                request.session.set_expiry(14 * 24 * 3600)  # 勾选了 = 记住2周
            else:
                request.session.set_expiry(0)  # 没勾选 = 关闭浏览器就登出
            
            # 根据角色跳转到不同页面
            if user.role == 'student':
                return redirect('student_my_activities')  # 普通学生直接去「我的活动」（80%时间看这个）
            elif user.role == 'system_admin':
                return redirect('system_dashboard')  # 系统管理员去专属控制台
            else:
                return redirect('console_home')  # 管理员去控制台首页
        else:
            messages.error(request, '邮箱或密码错误')
    
    return render(request, 'auth/login.html')


def user_register(request):
    """
    用户自主注册
    
    灵活的双模式：
    - 开学模式：REQUIRE_EMAIL_VERIFICATION = False → 直接注册成功
    - 平时模式：REQUIRE_EMAIL_VERIFICATION = True → 发邮件验证
    
    两种模式都保留 is_verified 字段，管理员随时可以查
    """
    from django.conf import settings
    from django.core.mail import send_mail
    from django.contrib.auth.tokens import default_token_generator
    from django.utils.http import urlsafe_base64_encode
    from django.utils.encoding import force_bytes
    
    if request.user.is_authenticated:
        if request.user.role == 'student':
            return redirect('student_my_activities')
        elif request.user.role == 'system_admin':
            return redirect('system_dashboard')
        else:
            return redirect('console_home')
    
    if request.method == 'POST':
        email = request.POST.get('email')
        password1 = request.POST.get('password1')
        password2 = request.POST.get('password2')
        
        if password1 != password2:
            messages.error(request, '两次密码不一致')
        elif User.objects.filter(email=email).exists():
            messages.error(request, '邮箱已被注册')
        else:
            # 🔒 最高安全标准：自主注册只能是学生！
            # ✅ 老师/管理员/社长 只能由 system_admin 后台手动创建！
            # ❌ 任何人不能自行注册成老师！
            # 防止有人抓包篡改！
            
            # 💡 干掉反人类的username字段：用邮箱当username
            # 前端不用填，后端自动赋值，用户完全感觉不到
            user = User.objects.create_user(
                username=email,  # 用邮箱当username，Django遗留问题完美解决
                email=email,
                password=password1,
                role='student',  # 强制学生身份！
                is_active=True,
                is_verified=False
            )
            
            if settings.REQUIRE_EMAIL_VERIFICATION:
                # 生成验证链接
                token = default_token_generator.make_token(user)
                uid = urlsafe_base64_encode(force_bytes(user.pk))
                verify_url = request.build_absolute_uri(f'/verify-email/{uid}/{token}/')
                
                # 发验证邮件
                send_mail(
                    '请验证您的邮箱 - 社团活动系统',
                    f'您好 {username}，\n\n请点击链接验证邮箱：\n{verify_url}\n\n如果不是您本人注册，请忽略此邮件。',
                    None,
                    [email],
                    fail_silently=True,
                )
                
                messages.success(request, '注册成功！请查收邮件点击验证链接后登录。')
            else:
                # 开学模式：不用验证，直接可以登录
                messages.success(request, '注册成功，请登录！管理员稍后会审核您的账号。')
            
            return redirect('login')
    
    return render(request, 'auth/register.html')


def verify_email(request, uidb64, token):
    """
    邮箱验证链接处理
    """
    from django.contrib.auth.tokens import default_token_generator
    from django.utils.http import urlsafe_base64_decode
    from django.utils.encoding import force_str
    
    try:
        uid = force_str(urlsafe_base64_decode(uidb64))
        user = User.objects.get(pk=uid)
    except (TypeError, ValueError, OverflowError, User.DoesNotExist):
        user = None
    
    if user is not None and default_token_generator.check_token(user, token):
        user.is_verified = True
        user.save()
        messages.success(request, '✅ 邮箱验证成功！您现在可以登录了。')
    else:
        messages.error(request, '❌ 验证链接无效或已过期')
    
    return redirect('login')


def user_logout(request):
    """用户登出"""
    logout(request)
    return redirect('home')


def profile(request):
    """
    个人资料编辑
    
    所有登录用户都可以访问
    可以修改用户名、密码
    角色、社团、学校只能由管理员修改
    """
    from django.contrib.messages import get_messages
    
    if not request.user.is_authenticated:
        return redirect('login')
    
    # ✅ 清理之前的messages，避免在profile页面显示历史消息
    list(get_messages(request))
    
    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        hobbies = request.POST.get('hobbies', '').strip()
        new_password = request.POST.get('new_password', '')
        confirm_password = request.POST.get('confirm_password', '')
        
        if username:
            request.user.username = username
            request.user.save()
            messages.success(request, '用户名已更新')
        
        if hobbies is not None:
            request.user.hobbies = hobbies
            request.user.save()
            messages.success(request, '兴趣爱好已更新，推荐更精准了')
        
        if new_password:
            if new_password != confirm_password:
                messages.error(request, '两次密码不一致')
            elif len(new_password) < 6:
                messages.error(request, '密码至少6位')
            else:
                request.user.set_password(new_password)
                request.user.save()
                update_session_auth_hash(request, request.user)
                messages.success(request, '密码已修改，请重新登录')
        
        return redirect('profile')
    
    return render(request, 'profile.html')


@role_required(['college_admin', 'school_admin', 'system_admin'])
def user_edit(request, pk):
    """
    管理员编辑用户信息
    
    可以设置用户角色、所属社团
    """
    user = get_object_or_404(User, pk=pk, school=request.school)
    orgs = Org.objects.filter(school=request.school).order_by('name')
    
    if request.method == 'POST':
        old_role = user.role
        old_org_id = user.org_id
        
        user.username = request.POST.get('username', user.username)
        
        # 🔒 权限核心校验：角色升级必须符合权限！
        new_role = request.POST.get('role', user.role)
        
        # 院级管理员绝不能提升成校级管理员或老师！
        if request.user.role == 'college_admin':
            # 院级老师只能把学生设成社团干部，不能设成任何管理员！
            if new_role in ['school_admin', 'system_admin', 'college_admin', 'teacher']:
                messages.error(request, '院级管理员没有权限设置校级/老师角色')
                return redirect('console_user_edit', pk=pk)
        
        # 只有机房系统管理员才能设成 system_admin！
        if new_role == 'system_admin' and request.user.role != 'system_admin':
            messages.error(request, '只有系统管理员才能设置系统管理员角色')
            return redirect('console_user_edit', pk=pk)
        
        user.role = new_role
        
        org_id = request.POST.get('org_id')
        user.org_id = org_id if org_id else None
        user.is_verified = bool(request.POST.get('is_verified'))
        user.is_active = bool(request.POST.get('is_active'))
        user.save()
        
        # 数据一致性交给 orgs.signals 全局处理
        # 任何地方改 User.org / User.role 都自动同步 Member表
        
        if old_role != user.role or old_org_id != user.org_id:
            messages.success(request, 'ROLE_CHANGED')
        else:
            messages.success(request, 'SAVED')
            
        return redirect('console_user_edit', pk=pk)
    
    # 强制从数据库重读最新数据
    user = User.objects.get(pk=pk)
    
    return render(request, 'console/user_edit.html', {
        'edit_user': user,
        'orgs': orgs,
    })
