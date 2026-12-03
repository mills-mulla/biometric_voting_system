import uuid
import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True
    dependencies = [
        ('elections', '0001_initial'),
        ('accounts', '0001_initial'),
    ]

    operations = [
        migrations.CreateModel(
            name='VoterRoll',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('election', models.OneToOneField(
                    on_delete=django.db.models.deletion.CASCADE,
                    related_name='voter_roll', to='elections.election',
                )),
            ],
        ),
        migrations.CreateModel(
            name='VoterRollEntry',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True)),
                ('status', models.CharField(
                    choices=[('pending', 'Pending'), ('approved', 'Approved'), ('rejected', 'Rejected')],
                    default='pending', max_length=10,
                )),
                ('has_voted', models.BooleanField(default=False)),
                ('registered_at', models.DateTimeField(auto_now_add=True)),
                ('reviewed_at', models.DateTimeField(blank=True, null=True)),
                ('rejection_reason', models.CharField(blank=True, max_length=300)),
                ('voter_roll', models.ForeignKey(
                    on_delete=django.db.models.deletion.CASCADE,
                    related_name='entries', to='voters.voterroll',
                )),
                ('voter', models.ForeignKey(
                    on_delete=django.db.models.deletion.CASCADE,
                    related_name='roll_entries', to=settings.AUTH_USER_MODEL,
                )),
                ('reviewed_by', models.ForeignKey(
                    blank=True, null=True,
                    on_delete=django.db.models.deletion.SET_NULL,
                    related_name='reviewed_entries', to=settings.AUTH_USER_MODEL,
                )),
            ],
            options={'ordering': ['-registered_at']},
        ),
        migrations.AlterUniqueTogether(
            name='voterrollentry',
            unique_together={('voter_roll', 'voter')},
        ),
    ]
