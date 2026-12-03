import hashlib
import json
import uuid
from django.db import models
from django.utils import timezone


class Organization(models.Model):
    name = models.CharField(max_length=200)
    slug = models.SlugField(unique=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name


class AuditLog(models.Model):
    class EventType(models.TextChoices):
        VOTER_REGISTERED      = 'voter_registered'
        VOTER_APPROVED        = 'voter_approved'
        VOTER_REJECTED        = 'voter_rejected'
        LOGIN_SUCCESS         = 'login_success'
        LOGIN_FAILED          = 'login_failed'
        LIVENESS_PASSED       = 'liveness_passed'
        LIVENESS_FAILED       = 'liveness_failed'
        VOTE_CAST             = 'vote_cast'
        ELECTION_CREATED      = 'election_created'
        ELECTION_STATUS_CHANGED = 'election_status_changed'
        CANDIDATE_ADDED       = 'candidate_added'
        CANDIDATE_LOCKED      = 'candidate_locked'
        RESULTS_PUBLISHED     = 'results_published'
        ADMIN_ACTION          = 'admin_action'
        DEDUP_MATCH           = 'dedup_match'
        CHAIN_VERIFIED        = 'chain_verified'
        CHAIN_BROKEN          = 'chain_broken'

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    event_type = models.CharField(max_length=50, choices=EventType.choices)
    actor_id = models.CharField(max_length=100, blank=True)   # user pk or 'system'
    actor_role = models.CharField(max_length=50, blank=True)
    target_id = models.CharField(max_length=100, blank=True)  # affected object pk
    target_type = models.CharField(max_length=100, blank=True)
    election_id = models.CharField(max_length=100, blank=True)
    payload = models.JSONField(default=dict)                  # non-PII details
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    timestamp = models.DateTimeField(default=timezone.now, editable=False)
    prev_hash = models.CharField(max_length=64, blank=True)
    entry_hash = models.CharField(max_length=64, blank=True)

    class Meta:
        ordering = ['timestamp']
        indexes = [
            models.Index(fields=['event_type']),
            models.Index(fields=['election_id']),
            models.Index(fields=['timestamp']),
        ]

    def compute_hash(self):
        data = {
            'prev_hash': self.prev_hash,
            'event_type': self.event_type,
            'actor_id': self.actor_id,
            'target_id': self.target_id,
            'election_id': self.election_id,
            'timestamp': self.timestamp.isoformat(),
            'payload': self.payload,
        }
        raw = json.dumps(data, sort_keys=True)
        return hashlib.sha256(raw.encode()).hexdigest()

    def save(self, *args, **kwargs):
        if not self.entry_hash:
            last = AuditLog.objects.order_by('-timestamp').first()
            self.prev_hash = last.entry_hash if last else ''
            self.entry_hash = self.compute_hash()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"[{self.timestamp:%Y-%m-%d %H:%M:%S}] {self.event_type} by {self.actor_id}"
