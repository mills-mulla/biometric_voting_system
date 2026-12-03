from django.urls import path
from . import views

app_name = 'elections'

urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    path('create/', views.create_election, name='create'),
    path('<uuid:pk>/', views.election_detail, name='detail'),
    path('<uuid:pk>/advance/', views.advance_status, name='advance'),
    path('<uuid:pk>/positions/add/', views.add_position, name='add_position'),
    path('positions/<uuid:position_pk>/candidates/add/', views.add_candidate, name='add_candidate'),
]
