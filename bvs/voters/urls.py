from django.urls import path
from . import views

urlpatterns = [
    path('register/', views.register_voter, name='register_voter'),
    path('login/', views.voter_login, name='voter_login'),
    path('logout/', views.voter_logout, name='voter_logout'),  # Logout URL
    path('profile/<int:voter_id>/', views.voter_profile, name='voter_profile'),  # Profile URL
    path('register/success/', views.voter_registration_success, name='voter_registration_success')
]