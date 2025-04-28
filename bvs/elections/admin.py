# elections/admin.py
from django.contrib import admin
from .models import Candidate, Vote

@admin.register(Candidate)
class CandidateAdmin(admin.ModelAdmin):
    list_display = ('name', 'party', 'is_active')
    list_filter = ('party', 'is_active')
    search_fields = ('name', 'party')

