from django.db import migrations
from django.core.management.color import no_style


ROLE_ROWS = (
    (1, "Administrator", "Managing all system functions"),
    (2, "Agent", "First line support user"),
    (3, "Supervisor", "Managing center agents"),
    (4, "Second Supervisor", "Second level support"),
)


def seed_roles(apps, schema_editor):
    Role = apps.get_model("users", "Roles")
    database = schema_editor.connection.alias
    manager = Role.objects.using(database)
    for role_id, name, description in ROLE_ROWS:
        manager.get_or_create(
            pk=role_id,
            defaults={"role_name": name, "role_description": description},
        )

    statements = schema_editor.connection.ops.sequence_reset_sql(no_style(), [Role])
    with schema_editor.connection.cursor() as cursor:
        for statement in statements:
            cursor.execute(statement)


class Migration(migrations.Migration):
    dependencies = [("users", "0001_initial")]
    operations = [migrations.RunPython(seed_roles, migrations.RunPython.noop)]
