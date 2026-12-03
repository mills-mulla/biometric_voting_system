import uuid
import secrets
from django.db import models


class Vote(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    roll_entry = models.ForeignKey(
        'voters.VoterRollEntry', on_delete=models.PROTECT, related_name='votes'
    )
    candidate = models.ForeignKey(
        'elections.Candidate', on_delete=models.PROTECT, related_name='votes'
    )
    position = models.ForeignKey(
        'elections.Position', on_delete=models.PROTECT, related_name='votes'
    )
    election = models.ForeignKey(
        'elections.Election', on_delete=models.PROTECT, related_name='votes'
    )
    # Opaque receipt token given to voter — proves they voted without revealing who for
    receipt_code = models.CharField(max_length=32, unique=True, editable=False)
    cast_at = models.DateTimeField(auto_now_add=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)

    class Meta:
        # DB-level guarantee: one vote per voter per position
        unique_together = ('roll_entry', 'position')

    def save(self, *args, **kwargs):
        if not self.receipt_code:
            self.receipt_code = secrets.token_hex(16)
        super().save(*args, **kwargs)

    def __str__(self):
        return f"Vote({self.receipt_code}) — {self.position}"
