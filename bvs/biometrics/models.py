import uuid
import json
from django.db import models
from django.conf import settings
from cryptography.fernet import Fernet


def _fernet():
    key = settings.BIOMETRIC_ENCRYPTION_KEY
    if not key:
        raise RuntimeError('BIOMETRIC_ENCRYPTION_KEY is not set.')
    return Fernet(key.encode() if isinstance(key, str) else key)


class FaceTemplate(models.Model):
    """Stores the encrypted 128-float face descriptor for one voter."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.OneToOneField(
        'accounts.User', on_delete=models.CASCADE, related_name='face_template'
    )
    # Encrypted JSON-encoded float list
    encrypted_descriptor = models.BinaryField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def set_descriptor(self, descriptor: list):
        """Encrypt and store a 128-float face descriptor."""
        raw = json.dumps(descriptor).encode()
        self.encrypted_descriptor = _fernet().encrypt(raw)

    def get_descriptor(self) -> list:
        """Decrypt and return the face descriptor."""
        raw = _fernet().decrypt(bytes(self.encrypted_descriptor))
        return json.loads(raw)

    def __str__(self):
        return f"FaceTemplate({self.user.full_name})"


class FingerprintCredential(models.Model):
    """Stores a WebAuthn credential for device-based fingerprint auth."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        'accounts.User', on_delete=models.CASCADE, related_name='fingerprint_credentials'
    )
    credential_id = models.BinaryField(unique=True)
    public_key = models.BinaryField()
    sign_count = models.PositiveBigIntegerField(default=0)
    device_name = models.CharField(max_length=100, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    last_used_at = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f"Fingerprint({self.user.full_name} — {self.device_name or 'unnamed'})"


class LivenessChallenge(models.Model):
    """One-time server-issued challenge that must be embedded in the face capture."""
    class Action(models.TextChoices):
        BLINK    = 'blink',     'Blink'
        TURN_LEFT  = 'turn_left',  'Turn Left'
        TURN_RIGHT = 'turn_right', 'Turn Right'
        SMILE    = 'smile',     'Smile'

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        'accounts.User', on_delete=models.CASCADE, related_name='liveness_challenges'
    )
    action = models.CharField(max_length=20, choices=Action.choices)
    issued_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()
    used = models.BooleanField(default=False)

    def __str__(self):
        return f"LivenessChallenge({self.user.full_name} — {self.action})"
