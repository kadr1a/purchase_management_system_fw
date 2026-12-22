from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [
        ("applications_web", "0003_alter_application_status"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]
    operations = [
        migrations.AddField(
            model_name="application",
            name="owner",
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name="applications",
                to=settings.AUTH_USER_MODEL,
                verbose_name="Автор",
            ),
        ),
        migrations.AlterModelOptions(
            name="application",
            options={
                "ordering": ["id"],
                "verbose_name": "Заявка",
                "verbose_name_plural": "Заявки",
                "permissions": [("manage_all_applications", "Может управлять всеми заявками")],
            },
        ),
    ]
