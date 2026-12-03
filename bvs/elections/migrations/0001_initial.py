import uuid
import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True
    dependencies = [
        ('accounts', '0001_initial'),
    ]

    operations = [
        migrations.CreateModel(
            name='Election',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True)),
                ('title', models.CharField(max_length=200)),
                ('description', models.TextField(blank=True)),
                ('status', models.CharField(
                    choices=[
                        ('draft', 'Draft'),
                        ('registration_open', 'Registration Open'),
                        ('registration_closed', 'Registration Closed'),
                        ('voting_open', 'Voting Open'),
                        ('voting_closed', 'Voting Closed'),
                        ('results_published', 'Results Published'),
                        ('archived', 'Archived'),
                    ],
                    default='draft', max_length=30,
                )),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('registration_opens_at', models.DateTimeField(blank=True, null=True)),
                ('registration_closes_at', models.DateTimeField(blank=True, null=True)),
                ('voting_opens_at', models.DateTimeField(blank=True, null=True)),
                ('voting_closes_at', models.DateTimeField(blank=True, null=True)),
                ('created_by', models.ForeignKey(
                    on_delete=django.db.models.deletion.PROTECT,
                    related_name='elections_created',
                    to=settings.AUTH_USER_MODEL,
                )),
            ],
            options={'ordering': ['-created_at']},
        ),
        migrations.CreateModel(
            name='Position',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True)),
                ('title', models.CharField(max_length=100)),
                ('order', models.PositiveIntegerField(default=0)),
                ('election', models.ForeignKey(
                    on_delete=django.db.models.deletion.CASCADE,
                    related_name='positions', to='elections.election',
                )),
            ],
            options={'ordering': ['order', 'title']},
        ),
        migrations.AlterUniqueTogether(
            name='position',
            unique_together={('election', 'title')},
        ),
        migrations.CreateModel(
            name='Candidate',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True)),
                ('name', models.CharField(max_length=200)),
                ('party', models.CharField(blank=True, max_length=100)),
                ('bio', models.TextField(blank=True)),
                ('manifesto', models.TextField(blank=True)),
                ('image', models.ImageField(blank=True, null=True, upload_to='candidates/')),
                ('is_active', models.BooleanField(default=True)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('position', models.ForeignKey(
                    on_delete=django.db.models.deletion.CASCADE,
                    related_name='candidates', to='elections.position',
                )),
            ],
            options={'ordering': ['name']},
        ),
    ]
