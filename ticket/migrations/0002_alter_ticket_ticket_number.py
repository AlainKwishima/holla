import ticket.models
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [('ticket', '0001_initial')]
    operations = [
        migrations.AlterField(
            model_name='ticket', name='ticket_number',
            field=models.CharField(default=ticket.models.get_ticket_number, max_length=200, unique=True),
        ),
    ]
