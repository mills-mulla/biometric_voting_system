from django.db.models import Count
from django.shortcuts import render, redirect,get_object_or_404
from django.contrib import messages
from .models import Vote, Candidate
from voters.models import Voter
from django.core.exceptions import ObjectDoesNotExist
import logging
from django.conf import settings
from django.utils import timezone
from django.db import transaction
logger = logging.getLogger(__name__)

def cast_vote(request):
    # Authentication check
    voter_id = request.session.get('voter_id')
    if not voter_id:
        messages.error(request, 'You must be logged in to vote.')
        return redirect('voter_login')

    try:
        voter = Voter.objects.get(national_id=voter_id)

        if voter.has_voted:
            messages.warning(request, 'You have already voted.')
            return redirect('view_results')

        # Get all positions with active candidates
        positions = Candidate.objects.filter(is_active=True)\
                          .values_list('position', flat=True)\
                          .distinct().order_by('position')
        
        # Initialize session data if not set
        if 'selected_candidates' not in request.session:
            request.session['selected_candidates'] = {}
        if 'current_position_index' not in request.session:
            request.session['current_position_index'] = 0

        selected_candidates = request.session['selected_candidates']
        current_position_index = request.session['current_position_index']
        positions_list = list(positions)
        
        

        # Initialize selected_candidates_details
        selected_candidates_details = {}
        for position, candidate_id in selected_candidates.items():
            try:
                candidate = Candidate.objects.get(id=candidate_id)
                selected_candidates_details[position] = candidate
            except Candidate.DoesNotExist:
                logger.error(f"Invalid candidate ID {candidate_id} for position {position}")
                continue

        # Prepare context for rendering
        current_position = positions_list[current_position_index] if positions_list else None
        candidates = Candidate.objects.filter(
            is_active=True,
            position=current_position
        ).order_by('name') if current_position else []
        
        context = {
            'review_mode': False,
            'positions': positions_list,
            'current_position': current_position,
            'candidates': candidates,
            'selected_candidate': selected_candidates.get(current_position),
            'selected_candidates': selected_candidates,
            'selected_candidates_details': selected_candidates_details,  # Add this line
            'is_last_position': current_position_index == len(positions_list) - 1,
            'is_first_position': current_position_index == 0,
            'progress': {
                'current': current_position_index + 1,
                'total': len(positions_list),
                'percent': int((current_position_index + 1) / len(positions_list) * 100) if positions_list else 0,
            }
        }


        if request.method == 'POST':
            if 'confirm_votes' in request.POST:
                # Final validation
                missing_positions = [pos for pos in positions_list if pos not in selected_candidates]
                if missing_positions:
                    messages.error(request, f'Please select candidates for: {", ".join(missing_positions)}')
                    request.session['current_position_index'] = positions_list.index(missing_positions[0])
                    return redirect('cast_vote')
                
                # Record votes
                with transaction.atomic():
                    for position, candidate_id in selected_candidates.items():
                        Vote.objects.create(
                            candidate_id=candidate_id,
                            position=position,
                            ip_address=get_client_ip(request)
                        )
                    voter.has_voted = True
                    voter.save()
                    request.session.flush()
                    messages.success(request, 'Vote submitted successfully!')
                    return redirect('view_results')
                
            elif 'review_votes' in request.POST:  
                # Validate all positions have selections
                missing_positions = [pos for pos in positions_list if pos not in selected_candidates]
                if missing_positions:
                    messages.error(request, f'Please select candidates for: {", ".join(missing_positions)}')
                    request.session['current_position_index'] = positions_list.index(missing_positions[0])
                    return redirect('cast_vote')
                
                # Set review mode and render template
                context['review_mode'] = True
                return render(request, 'elections/vote.html', context)

            elif 'candidate' in request.POST:
                # Save selection
                current_position = positions_list[current_position_index]
                selected_candidates[current_position] = request.POST['candidate']
                request.session['selected_candidates'] = selected_candidates
                
                # Auto-advance if not last position
                if current_position_index < len(positions_list) - 1:
                    request.session['current_position_index'] = current_position_index + 1
                return redirect('cast_vote')

            elif 'next_position' in request.POST:
                current_position = positions_list[current_position_index]
                if current_position not in selected_candidates:
                    messages.error(request, f'Please select a candidate for {current_position}')
                    return redirect('cast_vote')
                
                # Move to next position
                request.session['current_position_index'] = min(current_position_index + 1, len(positions_list) - 1)
                return redirect('cast_vote')

            elif 'prev_position' in request.POST:
                # Move back without validation
                request.session['current_position_index'] = max(current_position_index - 1, 0)
                return redirect('cast_vote')

        

        return render(request, 'elections/vote.html', context)

    except Voter.DoesNotExist:
        messages.error(request, 'Session expired. Please login again.')
        request.session.flush()
        return redirect('cast_vote')
    except Exception as e:
        logger.error(f"Voting error: {str(e)}")
        messages.error(request, 'An error occurred. Please try again.')
        return redirect('cast_vote')

    
# Helper functions (add these at the bottom of your views.py)
def get_client_ip(request):
    """Extract client IP address for audit logging"""
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        ip = x_forwarded_for.split(',')[0]
    else:
        ip = request.META.get('REMOTE_ADDR')
    return ip

def get_voting_window():
    """Optional: Add voting time window logic"""
    # Implement your voting period logic here
    return "2 hours remaining"  # Example

from django.db.models import Count

def view_results(request):
    # Get all Candidate objects and annotate vote count
    candidates = Candidate.objects.annotate(vote_count=Count('votes')).order_by('position', '-vote_count')

    grouped_results = {}
    total_votes_per_position = {}

    # First, calculate total votes per position
    for candidate in candidates:
        position = candidate.position
        if position not in grouped_results:
            grouped_results[position] = []
            total_votes_per_position[position] = 0
        total_votes_per_position[position] += candidate.vote_count

    # Add percentage and group candidates under their position
    for candidate in candidates:
        total_votes = total_votes_per_position[candidate.position]
        candidate.percentage = round((candidate.vote_count / total_votes) * 100, 2) if total_votes > 0 else 0
        grouped_results[candidate.position].append(candidate)

    context = {
        'grouped_results': grouped_results,
        'total_votes_per_position': total_votes_per_position,
    }

    return render(request, 'elections/results.html', context)


# View for adding a new candidate
def add_candidate(request):
    if request.method == 'POST':
        name = request.POST.get('name')
        party = request.POST.get('party')
        candidate = Candidate(name=name, party=party)
        candidate.save()
        messages.success(request, 'Candidate added successfully!')
        return redirect('view_results')
    return render(request, 'elections/add_candidate.html')

# View for editing a candidate
def edit_candidate(request, candidate_id):
    candidate = get_object_or_404(Candidate, id=candidate_id)
    if request.method == 'POST':
        candidate.name = request.POST.get('name')
        candidate.party = request.POST.get('party')
        candidate.save()
        messages.success(request, 'Candidate updated successfully!')
        return redirect('view_results')
    return render(request, 'elections/edit_candidate.html', {'candidate': candidate})

# View for deleting a candidate
def delete_candidate(request, candidate_id):
    candidate = get_object_or_404(Candidate, id=candidate_id)
    candidate.delete()
    messages.success(request, 'Candidate deleted successfully!')
    return redirect('view_results')