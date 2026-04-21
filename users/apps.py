from django.apps import AppConfig


class UsersConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'users'

    def ready(self):
        # যখন অ্যাপ রেডি হবে, তখন সিগন্যাল ফাইলটি ইম্পোর্ট হবে
        import users.signals

