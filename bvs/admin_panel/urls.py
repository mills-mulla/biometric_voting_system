# admin_panel/urls.py
from django.urls import path
from . import views

urlpatterns = [
    path('dashboard/', views.dashboard, name='dashboard'),
    path('voters/add/', views.add_voter, name='add_voter'),
    path('voters/edit/<int:voter_id>/', views.edit_voter, name='edit_voter'),
    path('voters/delete/<int:voter_id>/', views.delete_voter, name='delete_voter'),
    path('candidates/add/', views.add_candidate, name='add_candidate'),
    path('candidates/edit/<int:candidate_id>/', views.edit_candidate, name='edit_candidate'),
    path('candidates/delete/<int:candidate_id>/', views.delete_candidate, name='delete_candidate'),
]