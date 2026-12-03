from django.urls import path
from . import views

app_name = 'api'

urlpatterns = [
    path('biometrics/challenge/', views.liveness_challenge, name='liveness_challenge'),
    path('biometrics/enroll/', views.enroll_face, name='enroll_face'),
    path('biometrics/verify/', views.verify_face_view, name='verify_face'),
    path('webauthn/register/begin/', views.webauthn_register_begin, name='webauthn_register_begin'),
    path('webauthn/register/complete/', views.webauthn_register_complete, name='webauthn_register_complete'),
    path('webauthn/auth/begin/', views.webauthn_auth_begin, name='webauthn_auth_begin'),
    path('webauthn/auth/complete/', views.webauthn_auth_complete, name='webauthn_auth_complete'),
]
