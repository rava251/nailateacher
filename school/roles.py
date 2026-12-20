"""
Роли на сайте.

- Ученик — обычный зарегистрированный пользователь.
- Учитель — пользователь в группе «Учителя». Видит кабинет учителя,
  создаёт задания, проверяет работы, загружает методички.
- Главный админ — суперпользователь (createsuperuser). Может всё,
  в том числе назначать и снимать учителей.
"""
from functools import wraps

from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import Group, Permission
from django.core.exceptions import PermissionDenied

TEACHERS_GROUP = "Учителя"


def is_teacher(user):
    if not user.is_authenticated:
        return False
    return user.is_superuser or user.groups.filter(name=TEACHERS_GROUP).exists()


def teacher_required(view):
    """Пускает в представление только учителей и главного админа."""
    @login_required
    @wraps(view)
    def wrapper(request, *args, **kwargs):
        if not is_teacher(request.user):
            raise PermissionDenied
        return view(request, *args, **kwargs)
    return wrapper


def superuser_required(view):
    @login_required
    @wraps(view)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_superuser:
            raise PermissionDenied
        return view(request, *args, **kwargs)
    return wrapper


def ensure_teachers_group(**kwargs):
    """Создаёт группу «Учителя» со всеми правами на модели сайта (для Django admin)."""
    group, _ = Group.objects.get_or_create(name=TEACHERS_GROUP)
    perms = Permission.objects.filter(content_type__app_label="school")
    group.permissions.set(perms)
    return group


def make_teacher(user):
    user.groups.add(ensure_teachers_group())
    user.is_staff = True          # чтобы был доступ и в /admin/
    user.save(update_fields=["is_staff"])


def remove_teacher(user):
    user.groups.remove(ensure_teachers_group())
    if not user.is_superuser:
        user.is_staff = False
        user.save(update_fields=["is_staff"])
