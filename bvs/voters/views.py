# voters/views.py
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.core.exceptions import ValidationError
from django.conf import settings
from .models import Voter
import logging
import base64
import hashlib
import base64
import json
import numpy as np

logger = logging.getLogger(__name__)

def compare_faces(descriptor1, descriptor2, threshold=0.6):
    """Compare two face descriptors using cosine similarity"""
    try:
        # Convert descriptors to numpy arrays
        d1 = np.array(descriptor1)
        d2 = np.array(descriptor2)
        
        # Calculate cosine similarity
        similarity = np.dot(d1, d2) / (np.linalg.norm(d1) * np.linalg.norm(d2))
        return similarity > threshold
    except Exception as e:
        logger.error(f"Face comparison error: {str(e)}")
        return False

# voters/views.py
def register_voter(request):
    if request.method == 'POST':
        try:
            data = request.POST
            voter = Voter(
                name=data.get('name'),
                national_id=data.get('national_id')
            )
            
            # Handle facial data
            facial_data_str = data.get('facial_data')
            if facial_data_str:
                voter.set_facial_data(facial_data_str)
            
            # Handle fingerprint data (if implemented)
            fingerprint_data = data.get('fingerprint_data')
            if fingerprint_data:
                voter.set_fingerprint_data(fingerprint_data)
            
            voter.full_clean()
            voter.save()
            
            messages.success(request, 'Registration successful!')
            return redirect('voter_login')

        except ValidationError as e:
            messages.error(request, f'Validation error: {", ".join(e.messages)}')
        except Exception as e:
            messages.error(request, f'Registration failed: {str(e)}')
            logger.error(f"Registration error: {str(e)}")
    
    return render(request, 'voters/register.html')

def voter_login(request):
    if request.method == 'POST':
        try:
            national_id = request.POST.get('national_id', '').strip()
            facial_data = request.POST.get('facial_data', '').strip()
            
            # Validate inputs
            if not national_id or not facial_data:
                messages.error(request, 'National ID and facial data are required')
                return redirect('voter_login')
            
            if not national_id.isdigit() or len(national_id) != 8:
                messages.error(request, 'National ID must be 8 digits')
                return redirect('voter_login')
            
            # Get voter record
            voter = Voter.objects.get(national_id=national_id)
            
            # Verify facial data
            stored_descriptor = voter.get_facial_data()
            if not stored_descriptor:
                messages.error(request, 'No facial data registered for this voter')
                return redirect('voter_login')
            
            # Parse incoming descriptor
            try:
                if facial_data.startswith('['):
                    current_descriptor = json.loads(facial_data)
                else:
                    decoded = base64.b64decode(facial_data).decode('utf-8')
                    current_descriptor = json.loads(decoded)
            except Exception as e:
                logger.error(f"Facial data parsing error: {str(e)}")
                messages.error(request, 'Invalid facial data format')
                return redirect('voter_login')
            
            # Compare faces using numpy
            try:
                similarity = np.dot(
                    np.array(stored_descriptor),
                    np.array(current_descriptor)
                ) / (np.linalg.norm(stored_descriptor) * np.linalg.norm(current_descriptor))
                
                if similarity > 0.6:  # Adjust threshold as needed
                    request.session['voter_id'] = voter.national_id  # Store national_id
                    request.session['voter_name'] = voter.name
                    request.session.set_expiry(3600)  # 1 hour session
                    logger.info(f"Successful login for voter {national_id}")
                    return redirect('voter_profile', voter_id=national_id)
                else:
                    messages.error(request, 'Face recognition failed. Please try again.')
            except Exception as e:
                logger.error(f"Face comparison error: {str(e)}")
                messages.error(request, 'Authentication error. Please try again.')
                
        except Voter.DoesNotExist:
            logger.warning(f"Login attempt with non-existent national_id: {national_id}")
            messages.error(request, 'Voter not found. Please register first.')
        except Exception as e:
            logger.error(f"Login error: {str(e)}", exc_info=True)
            messages.error(request, 'Authentication failed. Please try again.')
    
    return render(request, 'voters/login.html')

def voter_logout(request):
    if 'voter_id' in request.session:
        voter_id = request.session['voter_id']
        request.session.flush()
        logger.info(f"Voter {voter_id} logged out")
        messages.success(request, 'Logged out successfully')
    return redirect('voter_login')

def voter_profile(request, voter_id):
    voter = get_object_or_404(Voter, national_id=voter_id)
    return render(request, 'voters/profile.html', {
        'voter': voter,
        'auth_method': request.session.get('auth_method', 'Unknown')
    })

def voter_registration_success(request):
    return render(request, 'voters/voter_registration_success.html')