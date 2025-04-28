from django.urls import path
from . import views

urlpatterns = [
    # Biometric Authentication
    path('authenticate/', views.authenticate_voter, name='authenticate_voter'),

    # Biometric Data Capture
    path('capture/', views.capture_biometric_data, name='capture_biometric_data'),

    # Biometric Data Matching
    path('match/', views.match_biometric_data, name='match_biometric_data'),
]