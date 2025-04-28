from django.shortcuts import render, redirect
from django.contrib import messages
from pyfingerprint.pyfingerprint import PyFingerprint

# View for biometric authentication
def authenticate_voter(request):
    if request.method == 'POST':
        try:
            # Initialize the fingerprint sensor
            f = PyFingerprint('/dev/ttyUSB0', 57600, 0xFFFFFFFF, 0x00000000)
            if f.verifyPassword() == False:
                raise ValueError('Fingerprint sensor could not be initialized!')

            # Search for a matching fingerprint
            if f.searchTemplate() == True:
                # If a match is found, set the voter ID in the session
                request.session['voter_id'] = f.getTemplateIndex()  # Example: Use template index as voter ID
                messages.success(request, 'Authentication successful!')
                return redirect('cast_vote')  # Redirect to voting page
            else:
                messages.error(request, 'Fingerprint not found. Please try again.')
                return render(request, 'biometrics/authenticate.html')
        except Exception as e:
            messages.error(request, f'Error: {str(e)}')
            return render(request, 'biometrics/authenticate.html')
    return render(request, 'biometrics/authenticate.html')

# View for capturing biometric data
def capture_biometric_data(request):
    if request.method == 'POST':
        try:
            # Initialize the fingerprint sensor
            f = PyFingerprint('/dev/ttyUSB0', 57600, 0xFFFFFFFF, 0x00000000)
            if f.verifyPassword() == False:
                raise ValueError('Fingerprint sensor could not be initialized!')

            # Capture the fingerprint
            f.readImage()
            f.convertImage(0x01)  # Store the fingerprint in buffer 1
            f.createTemplate()  # Create a template from the captured image
            template = f.downloadTemplate()  # Download the template for storage

            # Save the template to the database 
          
            messages.success(request, 'Fingerprint captured successfully!')
            return redirect('register_voter')  # Redirect to voter registration
        except Exception as e:
            messages.error(request, f'Error: {str(e)}')
            return render(request, 'biometrics/capture.html')
    return render(request, 'biometrics/capture.html')

# View for matching biometric data
def match_biometric_data(request):
    if request.method == 'POST':
        try:
            # Initialize the fingerprint sensor
            f = PyFingerprint('/dev/ttyUSB0', 57600, 0xFFFFFFFF, 0x00000000)
            if f.verifyPassword() == False:
                raise ValueError('Fingerprint sensor could not be initialized!')

            # Capture the fingerprint for matching
            f.readImage()
            f.convertImage(0x01)  # Store the fingerprint in buffer 1

            # Search for a matching fingerprint
            if f.searchTemplate() == True:
                messages.success(request, 'Fingerprint matched successfully!')
                return redirect('cast_vote')  # Redirect to voting page
            else:
                messages.error(request, 'Fingerprint not found. Please try again.')
                return render(request, 'biometrics/match.html')
        except Exception as e:
            messages.error(request, f'Error: {str(e)}')
            return render(request, 'biometrics/match.html')
    return render(request, 'biometrics/match.html')