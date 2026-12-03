from django.urls import path
from . import views

app_name = 'audit'

urlpatterns = [
    path('', views.public_log, name='public'),
    path('verify/', views.verify_chain, name='verify'),
]
