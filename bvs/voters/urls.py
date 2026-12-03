from django.urls import path
from . import views

app_name = 'voters'

urlpatterns = [
    path('register/<uuid:election_pk>/', views.register_for_election, name='register_for_election'),
    path('approvals/', views.approval_queue, name='approval_queue'),
    path('approvals/<uuid:entry_pk>/review/', views.review_entry, name='review_entry'),
]
