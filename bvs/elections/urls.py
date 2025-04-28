from django.urls import path
from . import views

urlpatterns = [
    # Voting Process
    path('vote/', views.cast_vote, name='cast_vote'),

    # Election Results
    path('results/', views.view_results, name='view_results'),

    # Candidate Management 
    path('candidates/add/', views.add_candidate, name='add_candidate'),
    path('candidates/edit/<int:candidate_id>/', views.edit_candidate, name='edit_candidate'),
    path('candidates/delete/<int:candidate_id>/', views.delete_candidate, name='delete_candidate'),
]