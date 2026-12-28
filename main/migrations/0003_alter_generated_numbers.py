import main.models
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [('main', '0002_initial')]
    operations = [
        migrations.AlterField(
            model_name='cases', name='case_number',
            field=models.CharField(default=main.models.case_number_default, max_length=20),
        ),
        migrations.AlterField(
            model_name='disposedcases', name='case_number',
            field=models.CharField(default=main.models.case_number_default, max_length=20),
        ),
        migrations.AlterField(
            model_name='historicalcases', name='case_number',
            field=models.CharField(default=main.models.case_number_default, max_length=20),
        ),
        migrations.AlterField(
            model_name='persons', name='person_number',
            field=models.CharField(default=main.models.person_number_default, max_length=20, null=True),
        ),
    ]
