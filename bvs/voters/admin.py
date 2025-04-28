# voters/admin.py
from django.contrib import admin
from .models import Voter

@admin.register(Voter)
class VoterAdmin(admin.ModelAdmin):
    list_display = ('name', 'national_id', 'has_voted', 'is_active')
    list_filter = ('has_voted', 'is_active')
    search_fields = ('name', 'national_id')
