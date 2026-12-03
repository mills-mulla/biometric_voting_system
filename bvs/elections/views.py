from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.core.exceptions import ValidationError
from core.services import write_audit
from core.models import AuditLog
from accounts.models import Role
from accounts.views import get_client_ip, require_role
from .models import Election, Position, Candidate, ElectionStatus


@login_required(login_url='accounts:login')
@require_role(Role.ELECTION_ADMIN, Role.SUPER_ADMIN)
def dashboard(request):
    elections = Election.objects.select_related('created_by').all()
    return render(request, 'elections/dashboard.html', {'elections': elections})


@login_required(login_url='accounts:login')
@require_role(Role.ELECTION_ADMIN, Role.SUPER_ADMIN)
def create_election(request):
    if request.method == 'POST':
        title = request.POST.get('title', '').strip()
        description = request.POST.get('description', '').strip()
        if not title:
            messages.error(request, 'Title is required.')
        else:
            election = Election.objects.create(
                title=title, description=description, created_by=request.user
            )
            write_audit(AuditLog.EventType.ELECTION_CREATED, actor=request.user,
                        target=election, target_type='Election',
                        election_id=str(election.pk),
                        payload={'title': title},
                        ip_address=get_client_ip(request))
            messages.success(request, f'Election "{title}" created.')
            return redirect('elections:detail', pk=election.pk)
    return render(request, 'elections/create.html')


@login_required(login_url='accounts:login')
def election_detail(request, pk):
    election = get_object_or_404(Election, pk=pk)
    positions = election.positions.prefetch_related('candidates').all()
    return render(request, 'elections/detail.html', {
        'election': election,
        'positions': positions,
        'can_manage': request.user.role in (Role.ELECTION_ADMIN, Role.SUPER_ADMIN),
    })


@login_required(login_url='accounts:login')
@require_role(Role.ELECTION_ADMIN, Role.SUPER_ADMIN)
def advance_status(request, pk):
    election = get_object_or_404(Election, pk=pk)
    if request.method == 'POST':
        try:
            new_status = election.advance_status()
            write_audit(AuditLog.EventType.ELECTION_STATUS_CHANGED, actor=request.user,
                        target=election, target_type='Election',
                        election_id=str(election.pk),
                        payload={'new_status': new_status},
                        ip_address=get_client_ip(request))
            messages.success(request, f'Election moved to: {election.get_status_display()}')
        except ValidationError as e:
            messages.error(request, str(e))
    return redirect('elections:detail', pk=pk)


@login_required(login_url='accounts:login')
@require_role(Role.ELECTION_ADMIN, Role.SUPER_ADMIN)
def add_position(request, pk):
    election = get_object_or_404(Election, pk=pk)
    if election.is_locked:
        messages.error(request, 'Positions cannot be added after registration opens.')
        return redirect('elections:detail', pk=pk)
    if request.method == 'POST':
        title = request.POST.get('title', '').strip()
        order = request.POST.get('order', 0)
        if title:
            Position.objects.get_or_create(election=election, title=title,
                                           defaults={'order': order})
            messages.success(request, f'Position "{title}" added.')
    return redirect('elections:detail', pk=pk)


@login_required(login_url='accounts:login')
@require_role(Role.ELECTION_ADMIN, Role.SUPER_ADMIN)
def add_candidate(request, position_pk):
    position = get_object_or_404(Position, pk=position_pk)
    if position.election.is_locked:
        messages.error(request, 'Candidates cannot be added after registration opens.')
        return redirect('elections:detail', pk=position.election.pk)
    if request.method == 'POST':
        try:
            candidate = Candidate(
                position=position,
                name=request.POST.get('name', '').strip(),
                party=request.POST.get('party', '').strip(),
                bio=request.POST.get('bio', '').strip(),
                manifesto=request.POST.get('manifesto', '').strip(),
                image=request.FILES.get('image'),
            )
            candidate.save()
            write_audit(AuditLog.EventType.CANDIDATE_ADDED, actor=request.user,
                        target=candidate, target_type='Candidate',
                        election_id=str(position.election.pk),
                        payload={'name': candidate.name, 'position': position.title},
                        ip_address=get_client_ip(request))
            messages.success(request, f'Candidate "{candidate.name}" added.')
        except ValidationError as e:
            messages.error(request, str(e))
    return redirect('elections:detail', pk=position.election.pk)
