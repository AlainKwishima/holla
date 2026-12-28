import calls.models
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [('calls', '0002_initial')]
    operations = [
        migrations.AlterField(
            model_name='endpoints', name='strat',
            field=models.CharField(blank=True, default=calls.models.get_strat, max_length=20),
        ),
    ]
