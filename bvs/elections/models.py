import uuid
from django.db import models
from django.utils import timezone
from django.core.exceptions import ValidationError


class ElectionStatus(models.TextChoices):
    DRAFT               = 'draft',               'Draft'
    REGISTRATION_OPEN   = 'registration_open',   'Registration Open'
    REGISTRATION_CLOSED = 'registration_closed', 'Registration Closed'
    VOTING_OPEN         = 'voting_open',          'Voting Open'
    VOTING_CLOSED       = 'voting_closed',        'Voting Closed'
    RESULTS_PUBLISHED   = 'results_published',    'Results Published'
    ARCHIVED            = 'archived',             'Archived'


# Valid forward transitions only — no skipping, no reversing
VALID_TRANSITIONS = {
    ElectionStatus.DRAFT:               ElectionStatus.REGISTRATION_OPEN,
    ElectionStatus.REGISTRATION_OPEN:   ElectionStatus.REGISTRATION_CLOSED,
    ElectionStatus.REGISTRATION_CLOSED: ElectionStatus.VOTING_OPEN,
    ElectionStatus.VOTING_OPEN:         ElectionStatus.VOTING_CLOSED,
    ElectionStatus.VOTING_CLOSED:       ElectionStatus.RESULTS_PUBLISHED,
    ElectionStatus.RESULTS_PUBLISHED:   ElectionStatus.ARCHIVED,
}


class Election(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    status = models.CharField(
        max_length=30, choices=ElectionStatus.choices, default=ElectionStatus.DRAFT
    )
    created_by = models.ForeignKey(
        'accounts.User', on_delete=models.PROTECT, related_name='elections_created'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    registration_opens_at = models.DateTimeField(null=True, blank=True)
    registration_closes_at = models.DateTimeField(null=True, blank=True)
    voting_opens_at = models.DateTimeField(null=True, blank=True)
    voting_closes_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.title} [{self.status}]"

    def advance_status(self):
        next_status = VALID_TRANSITIONS.get(self.status)
        if not next_status:
            raise ValidationError(f"Election cannot advance from '{self.status}'.")
        self.status = next_status
        self.save(update_fields=['status'])
        return next_status

    @property
    def is_locked(self):
        """Candidates and positions cannot be modified once registration opens."""
        return self.status != ElectionStatus.DRAFT

    @property
    def results_visible(self):
        return self.status in (ElectionStatus.RESULTS_PUBLISHED, ElectionStatus.ARCHIVED)


class Position(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    election = models.ForeignKey(Election, on_delete=models.CASCADE, related_name='positions')
    title = models.CharField(max_length=100)
    order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ['order', 'title']
        unique_together = ('election', 'title')

    def __str__(self):
        return f"{self.title} — {self.election.title}"


class Candidate(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    position = models.ForeignKey(Position, on_delete=models.CASCADE, related_name='candidates')
    name = models.CharField(max_length=200)
    party = models.CharField(max_length=100, blank=True)
    bio = models.TextField(blank=True)
    manifesto = models.TextField(blank=True)
    image = models.ImageField(upload_to='candidates/', blank=True, null=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return f"{self.name} ({self.position.title})"

    def save(self, *args, **kwargs):
        if self.position.election.is_locked:
            raise ValidationError('Candidates cannot be modified after registration opens.')
        super().save(*args, **kwargs)
