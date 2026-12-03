import django.utils.timezone
import uuid
from django.db import migrations, models


APPEND_ONLY_TRIGGER_SQL = """
CREATE OR REPLACE FUNCTION prevent_audit_log_mutation()
RETURNS TRIGGER AS $$
BEGIN
    RAISE EXCEPTION 'AuditLog is append-only. UPDATE and DELETE are not permitted.';
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER audit_log_append_only
BEFORE UPDATE OR DELETE ON core_auditlog
FOR EACH ROW EXECUTE FUNCTION prevent_audit_log_mutation();
"""

DROP_TRIGGER_SQL = """
DROP TRIGGER IF EXISTS audit_log_append_only ON core_auditlog;
DROP FUNCTION IF EXISTS prevent_audit_log_mutation();
"""


class Migration(migrations.Migration):

    initial = True
    dependencies = []

    operations = [
        migrations.CreateModel(
            name='Organization',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False)),
                ('name', models.CharField(max_length=200)),
                ('slug', models.SlugField(unique=True)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
            ],
        ),
        migrations.CreateModel(
            name='AuditLog',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('event_type', models.CharField(max_length=50, choices=[
                    ('voter_registered', 'Voter Registered'),
                    ('voter_approved', 'Voter Approved'),
                    ('voter_rejected', 'Voter Rejected'),
                    ('login_success', 'Login Success'),
                    ('login_failed', 'Login Failed'),
                    ('liveness_passed', 'Liveness Passed'),
                    ('liveness_failed', 'Liveness Failed'),
                    ('vote_cast', 'Vote Cast'),
                    ('election_created', 'Election Created'),
                    ('election_status_changed', 'Election Status Changed'),
                    ('candidate_added', 'Candidate Added'),
                    ('candidate_locked', 'Candidate Locked'),
                    ('results_published', 'Results Published'),
                    ('admin_action', 'Admin Action'),
                    ('dedup_match', 'Dedup Match'),
                    ('chain_verified', 'Chain Verified'),
                    ('chain_broken', 'Chain Broken'),
                ])),
                ('actor_id', models.CharField(blank=True, max_length=100)),
                ('actor_role', models.CharField(blank=True, max_length=50)),
                ('target_id', models.CharField(blank=True, max_length=100)),
                ('target_type', models.CharField(blank=True, max_length=100)),
                ('election_id', models.CharField(blank=True, max_length=100)),
                ('payload', models.JSONField(default=dict)),
                ('ip_address', models.GenericIPAddressField(blank=True, null=True)),
                ('timestamp', models.DateTimeField(default=django.utils.timezone.now, editable=False)),
                ('prev_hash', models.CharField(blank=True, max_length=64)),
                ('entry_hash', models.CharField(blank=True, max_length=64)),
            ],
            options={'ordering': ['timestamp']},
        ),
        migrations.AddIndex(
            model_name='auditlog',
            index=models.Index(fields=['event_type'], name='core_audit_event_idx'),
        ),
        migrations.AddIndex(
            model_name='auditlog',
            index=models.Index(fields=['election_id'], name='core_audit_election_idx'),
        ),
        migrations.AddIndex(
            model_name='auditlog',
            index=models.Index(fields=['timestamp'], name='core_audit_timestamp_idx'),
        ),
        migrations.RunSQL(sql=APPEND_ONLY_TRIGGER_SQL, reverse_sql=DROP_TRIGGER_SQL),
    ]
