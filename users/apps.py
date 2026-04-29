from django.apps import AppConfig

class UsersConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'users'

    # # 应用启动时，加载信号文件
    # def ready(self):
    #     import users.signals