"""Columna nativa pgvector para PostgreSQL; SQLite o PG sin extensión conservan el respaldo JSON."""
import logging

from django.db import migrations, models

logger = logging.getLogger(__name__)


def crear_vector(apps, schema_editor):
    if schema_editor.connection.vendor != "postgresql":
        return
    with schema_editor.connection.cursor() as cursor:
        cursor.execute("SELECT 1 FROM pg_available_extensions WHERE name = 'vector'")
        if cursor.fetchone() is None:
            logger.warning(
                "Extensión pgvector no disponible en PostgreSQL; se conserva respaldo JSON hasta instalar postgresql-18-pgvector."
            )
            return
    schema_editor.execute("CREATE EXTENSION IF NOT EXISTS vector")
    schema_editor.execute(
        "ALTER TABLE asistente_ia_conocimiento ADD COLUMN IF NOT EXISTS embedding_vector vector"
    )


class Migration(migrations.Migration):
    dependencies = [("asistente_ia", "0001_initial")]
    operations = [
        migrations.AddField(
            model_name="documentoconocimiento",
            name="embedding_motor",
            field=models.CharField(max_length=150, default="local-ngram", blank=True),
        ),
        migrations.RunPython(crear_vector, migrations.RunPython.noop),
    ]
