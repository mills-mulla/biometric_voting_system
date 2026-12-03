from django.urls import path
from . import views

app_name = 'voting'

urlpatterns = [
    path('', views.home, name='home'),
    path('<uuid:election_pk>/cast/', views.cast_vote, name='cast'),
    path('<uuid:election_pk>/receipt/', views.receipt, name='receipt'),
    path('<uuid:election_pk>/results/', views.results, name='results'),
]
