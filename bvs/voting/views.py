from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.db import transaction, IntegrityError
from core.services import write_audit
from core.models import AuditLog
from accounts.models import Role
from accounts.views import get_client_ip, require_role
from elections.models import Election, ElectionStatus, Position, Candidate
from voters.models import VoterRollEntry, RegistrationStatus
from .models import Vote


@login_required(login_url='accounts:login')
def home(request):
    """Voter landing — shows elections they can register for or vote in."""
    open_elections = Election.objects.filter(
        status__in=[ElectionStatus.REGISTRATION_OPEN, ElectionStatus.VOTING_OPEN]
    )
    my_entries = {
        e.voter_roll.election_id: e
        for e in VoterRollEntry.objects.filter(
            voter=request.user
        ).select_related('voter_roll__election')
        if hasattr(e.voter_roll, 'election')
    }
    return render(request, 'voting/home.html', {
        'elections': open_elections,
        'my_entries': my_entries,
    })


@login_required(login_url='accounts:login')
@require_role(Role.VOTER)
def cast_vote(request, election_pk):
    election = get_object_or_404(Election, pk=election_pk, status=ElectionStatus.VOTING_OPEN)

    try:
        roll_entry = VoterRollEntry.objects.get(
            voter_roll__election=election,
            voter=request.user,
            status=RegistrationStatus.APPROVED,
        )
    except VoterRollEntry.DoesNotExist:
        messages.error(request, 'You are not on the approved voter roll for this election.')
        return redirect('voting:home')

    if roll_entry.has_voted:
        messages.warning(request, 'You have already voted in this election.')
        return redirect('voting:receipt', election_pk=election_pk)

    positions = list(election.positions.prefetch_related('candidates').order_by('order', 'title'))

    if request.method == 'POST':
        if 'confirm' in request.POST:
            # Final submission — validate all positions have a selection
            selections = {}
            errors = []
            for pos in positions:
                cid = request.session.get(f'vote_{election_pk}_{pos.pk}')
                if not cid:
                    errors.append(f'Please select a candidate for {pos.title}.')
                else:
                    selections[pos] = cid

            if errors:
                for e in errors:
                    messages.error(request, e)
                return redirect('voting:cast', election_pk=election_pk)

            try:
                with transaction.atomic():
                    for pos, cid in selections.items():
                        candidate = get_object_or_404(
                            Candidate, pk=cid, position=pos, is_active=True
                        )
                        Vote.objects.create(
                            roll_entry=roll_entry,
                            candidate=candidate,
                            position=pos,
                            election=election,
                            ip_address=get_client_ip(request),
                        )
                    roll_entry.has_voted = True
                    roll_entry.save(update_fields=['has_voted'])

                write_audit(AuditLog.EventType.VOTE_CAST, actor=request.user,
                            election_id=str(election.pk),
                            payload={'positions_voted': len(selections)},
                            ip_address=get_client_ip(request))

                # Clear vote session data
                for pos in positions:
                    request.session.pop(f'vote_{election_pk}_{pos.pk}', None)
                request.session.pop(f'vote_review_{election_pk}', None)

                messages.success(request, 'Your vote has been cast successfully.')
                return redirect('voting:receipt', election_pk=election_pk)

            except IntegrityError:
                messages.error(request, 'You have already voted in this election.')
                return redirect('voting:home')

        elif 'review' in request.POST:
            # Save selections to session and show review page
            for pos in positions:
                cid = request.POST.get(f'candidate_{pos.pk}')
                if cid:
                    request.session[f'vote_{election_pk}_{pos.pk}'] = cid
            request.session[f'vote_review_{election_pk}'] = True
            return redirect('voting:cast', election_pk=election_pk)

        else:
            # Save individual selection and stay on page
            for pos in positions:
                cid = request.POST.get(f'candidate_{pos.pk}')
                if cid:
                    request.session[f'vote_{election_pk}_{pos.pk}'] = cid
            return redirect('voting:cast', election_pk=election_pk)

    review_mode = request.session.get(f'vote_review_{election_pk}', False)
    selections = {}
    for pos in positions:
        cid = request.session.get(f'vote_{election_pk}_{pos.pk}')
        if cid:
            try:
                selections[str(pos.pk)] = Candidate.objects.get(pk=cid)
            except Candidate.DoesNotExist:
                pass

    return render(request, 'voting/cast.html', {
        'election': election,
        'positions': positions,
        'selections': selections,
        'review_mode': review_mode,
        'progress': {
            'voted': len(selections),
            'total': len(positions),
            'percent': int(len(selections) / len(positions) * 100) if positions else 0,
        },
    })


@login_required(login_url='accounts:login')
def receipt(request, election_pk):
    election = get_object_or_404(Election, pk=election_pk)
    try:
        roll_entry = VoterRollEntry.objects.get(
            voter_roll__election=election, voter=request.user
        )
    except VoterRollEntry.DoesNotExist:
        return redirect('voting:home')
    votes = Vote.objects.filter(roll_entry=roll_entry).select_related('position')
    return render(request, 'voting/receipt.html', {
        'election': election,
        'votes': votes,
        'roll_entry': roll_entry,
    })


def results(request, election_pk):
    """Public results page — only shows data after RESULTS_PUBLISHED."""
    election = get_object_or_404(Election, pk=election_pk)
    if not election.results_visible:
        return render(request, 'voting/results_pending.html', {'election': election})

    positions = election.positions.prefetch_related('candidates__votes').all()
    grouped = []
    for pos in positions:
        candidates = list(pos.candidates.filter(is_active=True))
        total = sum(c.votes.filter(election=election).count() for c in candidates)
        ranked = []
        for c in candidates:
            count = c.votes.filter(election=election).count()
            ranked.append({
                'candidate': c,
                'votes': count,
                'percent': round(count / total * 100, 1) if total else 0,
            })
        ranked.sort(key=lambda x: x['votes'], reverse=True)
        grouped.append({'position': pos, 'candidates': ranked, 'total': total})

    return render(request, 'voting/results.html', {
        'election': election,
        'grouped': grouped,
    })
