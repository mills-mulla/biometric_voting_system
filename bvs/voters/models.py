import uuid
from django.db import models


class RegistrationStatus(models.TextChoices):
    PENDING  = 'pending',  'Pending'
    APPROVED = 'approved', 'Approved'
    REJECTED = 'rejected', 'Rejected'


class VoterRoll(models.Model):
    """One VoterRoll per Election — the approved list of voters."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    election = models.OneToOneField(
        'elections.Election', on_delete=models.CASCADE, related_name='voter_roll'
    )
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Voter Roll — {self.election.title}"


class VoterRollEntry(models.Model):
    """A voter's registration request for a specific election."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    voter_roll = models.ForeignKey(VoterRoll, on_delete=models.CASCADE, related_name='entries')
    voter = models.ForeignKey(
        'accounts.User', on_delete=models.CASCADE, related_name='roll_entries'
    )
    status = models.CharField(
        max_length=10, choices=RegistrationStatus.choices, default=RegistrationStatus.PENDING
    )
    has_voted = models.BooleanField(default=False)
    registered_at = models.DateTimeField(auto_now_add=True)
    reviewed_by = models.ForeignKey(
        'accounts.User', on_delete=models.SET_NULL, null=True, blank=True,
        related_name='reviewed_entries'
    )
    reviewed_at = models.DateTimeField(null=True, blank=True)
    rejection_reason = models.CharField(max_length=300, blank=True)

    class Meta:
        unique_together = ('voter_roll', 'voter')
        ordering = ['-registered_at']

    def __str__(self):
        return f"{self.voter.full_name} → {self.voter_roll.election.title} [{self.status}]"
