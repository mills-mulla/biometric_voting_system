from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.utils import timezone
from core.services import write_audit
from core.models import AuditLog
from accounts.models import Role
from accounts.views import get_client_ip, require_role
from elections.models import Election, ElectionStatus
from .models import VoterRoll, VoterRollEntry, RegistrationStatus


@login_required(login_url='accounts:login')
@require_role(Role.VOTER)
def register_for_election(request, election_pk):
    election = get_object_or_404(Election, pk=election_pk,
                                 status=ElectionStatus.REGISTRATION_OPEN)
    roll, _ = VoterRoll.objects.get_or_create(election=election)

    if VoterRollEntry.objects.filter(voter_roll=roll, voter=request.user).exists():
        messages.info(request, 'You have already registered for this election.')
        return redirect('voting:home')

    if request.method == 'POST':
        VoterRollEntry.objects.create(voter_roll=roll, voter=request.user)
        write_audit(AuditLog.EventType.VOTER_REGISTERED, actor=request.user,
                    election_id=str(election.pk),
                    payload={'election': election.title},
                    ip_address=get_client_ip(request))
        messages.success(request, 'Registration submitted. Awaiting officer approval.')
        return redirect('voting:home')

    return render(request, 'voters/register_for_election.html', {'election': election})


@login_required(login_url='accounts:login')
@require_role(Role.ELECTION_OFFICER, Role.ELECTION_ADMIN, Role.SUPER_ADMIN)
def approval_queue(request):
    pending = VoterRollEntry.objects.filter(
        status=RegistrationStatus.PENDING
    ).select_related('voter', 'voter_roll__election').order_by('registered_at')
    return render(request, 'voters/approval_queue.html', {'entries': pending})


@login_required(login_url='accounts:login')
@require_role(Role.ELECTION_OFFICER, Role.ELECTION_ADMIN, Role.SUPER_ADMIN)
def review_entry(request, entry_pk):
    entry = get_object_or_404(VoterRollEntry, pk=entry_pk,
                              status=RegistrationStatus.PENDING)
    if request.method == 'POST':
        action = request.POST.get('action')
        ip = get_client_ip(request)
        if action == 'approve':
            entry.status = RegistrationStatus.APPROVED
            entry.reviewed_by = request.user
            entry.reviewed_at = timezone.now()
            entry.save(update_fields=['status', 'reviewed_by', 'reviewed_at'])
            write_audit(AuditLog.EventType.VOTER_APPROVED, actor=request.user,
                        target=entry.voter, target_type='User',
                        election_id=str(entry.voter_roll.election.pk),
                        payload={'voter': entry.voter.full_name},
                        ip_address=ip)
            messages.success(request, f'{entry.voter.full_name} approved.')
        elif action == 'reject':
            reason = request.POST.get('reason', '').strip()
            entry.status = RegistrationStatus.REJECTED
            entry.reviewed_by = request.user
            entry.reviewed_at = timezone.now()
            entry.rejection_reason = reason
            entry.save(update_fields=['status', 'reviewed_by', 'reviewed_at', 'rejection_reason'])
            write_audit(AuditLog.EventType.VOTER_REJECTED, actor=request.user,
                        target=entry.voter, target_type='User',
                        election_id=str(entry.voter_roll.election.pk),
                        payload={'voter': entry.voter.full_name, 'reason': reason},
                        ip_address=ip)
            messages.warning(request, f'{entry.voter.full_name} rejected.')
    return redirect('voters:approval_queue')
