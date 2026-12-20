from django.apps import AppConfig
from django.db.models.signals import post_migrate


class SchoolConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "school"
    verbose_name = "Класс Наили"

    def ready(self):
        from .roles import ensure_teachers_group
        # после каждого migrate проверяем, что группа «Учителя» есть и у неё все права
        post_migrate.connect(lambda sender, **kw: ensure_teachers_group(), sender=self, weak=False)
