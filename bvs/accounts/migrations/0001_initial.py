import uuid
import django.contrib.auth.models
import django.utils.timezone
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    initial = True
    dependencies = [
        ('auth', '0012_alter_user_first_name_max_length'),
    ]

    operations = [
        migrations.CreateModel(
            name='User',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('password', models.CharField(max_length=128, verbose_name='password')),
                ('last_login', models.DateTimeField(blank=True, null=True, verbose_name='last login')),
                ('is_superuser', models.BooleanField(default=False)),
                ('email', models.EmailField(max_length=254, unique=True)),
                ('full_name', models.CharField(max_length=200)),
                ('national_id', models.CharField(blank=True, max_length=20)),
                ('role', models.CharField(
                    choices=[
                        ('super_admin', 'Super Admin'),
                        ('election_admin', 'Election Admin'),
                        ('election_officer', 'Election Officer'),
                        ('voter', 'Voter'),
                        ('observer', 'Observer'),
                    ],
                    default='voter',
                    max_length=20,
                )),
                ('is_active', models.BooleanField(default=True)),
                ('is_staff', models.BooleanField(default=False)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('groups', models.ManyToManyField(blank=True, related_name='accounts_user_set', to='auth.group')),
                ('user_permissions', models.ManyToManyField(blank=True, related_name='accounts_user_set', to='auth.permission')),
            ],
            options={'abstract': False},
        ),
        migrations.AddIndex(
            model_name='user',
            index=models.Index(fields=['national_id'], name='accounts_user_natid_idx'),
        ),
        migrations.AddIndex(
            model_name='user',
            index=models.Index(fields=['role'], name='accounts_user_role_idx'),
        ),
    ]
