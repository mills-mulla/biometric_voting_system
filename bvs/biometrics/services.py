import random
import numpy as np
from datetime import timedelta
from django.utils import timezone
from django.conf import settings
from .models import FaceTemplate, LivenessChallenge


def cosine_similarity(a: list, b: list) -> float:
    va, vb = np.array(a), np.array(b)
    denom = np.linalg.norm(va) * np.linalg.norm(vb)
    return float(np.dot(va, vb) / denom) if denom else 0.0


def verify_face(user, descriptor: list) -> bool:
    """
    Compare incoming descriptor against the stored template for this user.
    Returns True if similarity exceeds FACE_SIMILARITY_THRESHOLD.
    """
    try:
        template = FaceTemplate.objects.get(user=user)
    except FaceTemplate.DoesNotExist:
        return False
    stored = template.get_descriptor()
    sim = cosine_similarity(stored, descriptor)
    return sim >= settings.FACE_SIMILARITY_THRESHOLD


def check_duplicate(descriptor: list, exclude_user=None) -> bool:
    """
    Check if this descriptor matches any existing voter (deduplication at registration).
    Returns True if a duplicate is found — registration should be blocked.
    """
    threshold = settings.FACE_DEDUP_THRESHOLD
    qs = FaceTemplate.objects.all()
    if exclude_user:
        qs = qs.exclude(user=exclude_user)
    for template in qs:
        stored = template.get_descriptor()
        if cosine_similarity(stored, descriptor) >= threshold:
            return True
    return False


def store_face_template(user, descriptor: list):
    """Save or update the face template for a user."""
    template, _ = FaceTemplate.objects.get_or_create(user=user)
    template.set_descriptor(descriptor)
    template.save()


def issue_liveness_challenge(user) -> LivenessChallenge:
    """Issue a fresh one-time liveness challenge for the user."""
    # Expire any unused previous challenges
    LivenessChallenge.objects.filter(user=user, used=False).update(used=True)
    action = random.choice(list(LivenessChallenge.Action.values))
    ttl = getattr(settings, 'LIVENESS_CHALLENGE_TTL', 60)
    return LivenessChallenge.objects.create(
        user=user,
        action=action,
        expires_at=timezone.now() + timedelta(seconds=ttl),
    )


def consume_liveness_challenge(challenge_id: str, user) -> tuple[bool, str]:
    """
    Mark a challenge as used. Returns (success, error_message).
    Called after the client completes the liveness action.
    """
    try:
        challenge = LivenessChallenge.objects.get(pk=challenge_id, user=user, used=False)
    except LivenessChallenge.DoesNotExist:
        return False, 'Invalid or already used challenge.'
    if timezone.now() > challenge.expires_at:
        return False, 'Liveness challenge expired. Please try again.'
    challenge.used = True
    challenge.save(update_fields=['used'])
    return True, ''
