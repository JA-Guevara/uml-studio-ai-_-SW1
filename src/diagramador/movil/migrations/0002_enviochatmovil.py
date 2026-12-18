import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("movil", "0001_initial"), migrations.swappable_dependency(settings.AUTH_USER_MODEL)]
    operations = [
        migrations.CreateModel(
            name="EnvioChatMovil",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("diagrama_id", models.UUIDField()),
                ("id_local", models.CharField(max_length=120)),
                ("canal", models.CharField(max_length=20)),
                ("tipo", models.CharField(max_length=20)),
                ("mensaje_hash", models.CharField(max_length=64)),
                ("respuesta", models.JSONField(default=dict)),
                ("creado_en", models.DateTimeField(auto_now_add=True)),
                ("usuario", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, to=settings.AUTH_USER_MODEL)),
            ],
            options={"db_table": "movil_envio_chat", "constraints": [models.UniqueConstraint(fields=("usuario", "diagrama_id", "id_local"), name="uq_movil_envio_chat")]},
        ),
    ]
