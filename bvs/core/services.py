from .models import AuditLog


def write_audit(
    event_type,
    *,
    actor=None,
    actor_role='',
    target=None,
    target_type='',
    election_id='',
    payload=None,
    ip_address=None,
):
    """
    Single entry point for writing audit log entries.
    Every app calls this — never writes to AuditLog directly.

    Usage:
        write_audit(
            AuditLog.EventType.VOTE_CAST,
            actor=request.user,
            election_id=str(election.pk),
            payload={'candidate_id': str(candidate.pk), 'position': position},
            ip_address=get_client_ip(request),
        )
    """
    actor_id = str(actor.pk) if actor else 'system'
    role = actor_role or (actor.role if actor and hasattr(actor, 'role') else '')
    target_id = str(target.pk) if target and hasattr(target, 'pk') else str(target or '')

    AuditLog.objects.create(
        event_type=event_type,
        actor_id=actor_id,
        actor_role=role,
        target_id=target_id,
        target_type=target_type,
        election_id=str(election_id),
        payload=payload or {},
        ip_address=ip_address,
    )
