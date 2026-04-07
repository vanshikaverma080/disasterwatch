from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ('disaster_app', '0001_initial'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name='Notification',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('title', models.CharField(max_length=200)),
                ('message', models.TextField()),
                ('notif_type', models.CharField(
                    choices=[
                        ('alert_created', 'New Alert'),
                        ('alert_updated', 'Alert Updated'),
                        ('report_verified', 'Report Verified'),
                        ('system', 'System Message'),
                    ],
                    default='alert_created',
                    max_length=20,
                )),
                ('disaster_type', models.CharField(
                    blank=True,
                    choices=[
                        ('earthquake', 'Earthquake'),
                        ('flood', 'Flood'),
                        ('wildfire', 'Wildfire'),
                        ('cyclone', 'Cyclone'),
                    ],
                    max_length=20,
                )),
                ('is_read', models.BooleanField(default=False)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('alert', models.ForeignKey(
                    blank=True,
                    null=True,
                    on_delete=django.db.models.deletion.SET_NULL,
                    related_name='notifications',
                    to='disaster_app.alert',
                )),
                ('user', models.ForeignKey(
                    on_delete=django.db.models.deletion.CASCADE,
                    related_name='notifications',
                    to=settings.AUTH_USER_MODEL,
                )),
            ],
            options={
                'ordering': ['-created_at'],
            },
        ),
    ]
