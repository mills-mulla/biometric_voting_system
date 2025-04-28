# admin/views.py
from itertools import count
from django.shortcuts import render
from voters.models import Voter
from elections.models import Candidate, Vote

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from voters.models import Voter
from elections.models import Candidate

# Add Voter
def add_voter(request):
    if request.method == 'POST':
        name = request.POST.get('name')
        national_id = request.POST.get('national_id')
        voter = Voter(name=name, national_id=national_id)
        voter.save()
        messages.success(request, 'Voter added successfully!')
        return redirect('dashboard')  # Redirect to admin dashboard
    return render(request, 'admin/add_voter.html')

# Edit Voter
def edit_voter(request, voter_id):
    voter = get_object_or_404(Voter, id=voter_id)
    if request.method == 'POST':
        voter.name = request.POST.get('name')
        voter.national_id = request.POST.get('national_id')
        voter.save()
        messages.success(request, 'Voter updated successfully!')
        return redirect('dashboard')  # Redirect to admin dashboard
    return render(request, 'admin/edit_voter.html', {'voter': voter})

# Delete Voter
def delete_voter(request, voter_id):
    voter = get_object_or_404(Voter, id=voter_id)
    voter.delete()
    messages.success(request, 'Voter deleted successfully!')
    return redirect('dashboard')  # Redirect to admin dashboard

# Add Candidate
def add_candidate(request):
    if request.method == 'POST':
        name = request.POST.get('name')
        party = request.POST.get('party')
        position = request.POST.get('position')
        region = request.POST.get('region')
        bio = request.POST.get('bio')
        age = request.POST.get('age')
        qualification = request.POST.get('qualification')
        experience_years = request.POST.get('experience_years')
        contact_email = request.POST.get('contact_email')
        manifesto = request.POST.get('manifesto')
        image = request.FILES.get('image')

        candidate = Candidate(
            name=name,
            party=party,
            position=position,
            region=region,
            bio=bio,
            age=age or None,
            qualification=qualification,
            experience_years=experience_years or None,
            contact_email=contact_email,
            manifesto=manifesto,
            image=image
        )
        candidate.save()
        messages.success(request, 'Candidate added successfully!')
        return redirect('dashboard')

    return render(request, 'admin/add_candidate.html')

# Edit Candidate
def edit_candidate(request, candidate_id):
    candidate = get_object_or_404(Candidate, id=candidate_id)
    if request.method == 'POST':
        candidate.name = request.POST.get('name')
        candidate.party = request.POST.get('party')
        candidate.save()
        messages.success(request, 'Candidate updated successfully!')
        return redirect('dashboard')  # Redirect to admin dashboard
    return render(request, 'admin/edit_candidate.html', {'candidate': candidate})

# Delete Candidate
def delete_candidate(request, candidate_id):
    candidate = get_object_or_404(Candidate, id=candidate_id)
    candidate.delete()
    messages.success(request, 'Candidate deleted successfully!')
    return redirect('dashboard')  # Redirect to admin dashboard

def dashboard(request):
    voters = Voter.objects.all()
    candidates = Candidate.objects.all()
    return render(request, 'admin/dashboard.html', {
        'voters': voters,
        'candidates': candidates,
    })