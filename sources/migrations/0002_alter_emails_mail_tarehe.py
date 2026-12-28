from django.db import migrations, models
import django.utils.timezone


class Migration(migrations.Migration):
    dependencies = [('sources', '0001_initial')]
    operations = [
        migrations.AlterField(
            model_name='emails', name='mail_tarehe',
            field=models.CharField(default=django.utils.timezone.now, max_length=100),
        ),
    ]
