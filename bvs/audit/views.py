from django.shortcuts import render, get_object_or_404
from django.http import JsonResponse
from django.core.paginator import Paginator
from core.models import AuditLog
from elections.models import Election


def public_log(request):
    """Publicly accessible audit log — paginated, filterable by election."""
    election_id = request.GET.get('election')
    qs = AuditLog.objects.all()
    if election_id:
        qs = qs.filter(election_id=election_id)

    paginator = Paginator(qs, 50)
    page = paginator.get_page(request.GET.get('page', 1))
    elections = Election.objects.values('id', 'title').order_by('-created_at')

    return render(request, 'audit/log.html', {
        'page': page,
        'elections': elections,
        'selected_election': election_id,
    })


def verify_chain(request):
    """
    Verify the integrity of the audit log hash chain.
    Returns JSON — safe to call from any client.
    """
    entries = AuditLog.objects.order_by('timestamp')
    broken_at = None
    checked = 0

    prev_hash = ''
    for entry in entries:
        expected = entry.compute_hash()
        if entry.entry_hash != expected or entry.prev_hash != prev_hash:
            broken_at = str(entry.id)
            break
        prev_hash = entry.entry_hash
        checked += 1

    ok = broken_at is None
    AuditLog.objects.create(
        event_type=AuditLog.EventType.CHAIN_VERIFIED if ok else AuditLog.EventType.CHAIN_BROKEN,
        actor_id='system',
        payload={'checked': checked, 'broken_at': broken_at},
    )

    return JsonResponse({
        'ok': ok,
        'entries_checked': checked,
        'broken_at': broken_at,
        'message': 'Chain intact.' if ok else f'Chain broken at entry {broken_at}.',
    })
