from django.core.management.base import BaseCommand
from django.contrib.auth.models import Group, Permission
from django.contrib.contenttypes.models import ContentType
from applications_web.models import Application


class Command(BaseCommand):
    help = "Создаёт группу сотрудников закупок и назначает разрешения."

    def add_arguments(self, parser):
        parser.add_argument(
            "--username",
            help="Логин существующего тестового пользователя для включения в группу.",
        )

    def handle(self, *args, **options):
        group, _ = Group.objects.get_or_create(name="Менеджеры закупок")
        content_type = ContentType.objects.get_for_model(Application)
        permissions = Permission.objects.filter(content_type=content_type, codename__in=[
            "view_application", "add_application", "change_application", "manage_all_applications",
        ])
        group.permissions.set(permissions)
        username = options.get("username")
        if username:
            from users.models import User
            user = User.objects.get(username=username)
            user.groups.add(group)
            self.stdout.write(self.style.SUCCESS(f"Пользователь {username} добавлен в группу."))
        self.stdout.write(self.style.SUCCESS("Группа «Менеджеры закупок» настроена."))
