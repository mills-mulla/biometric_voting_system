from django.contrib import admin
from .models import VoterRoll, VoterRollEntry


@admin.register(VoterRoll)
class VoterRollAdmin(admin.ModelAdmin):
    list_display = ('election', 'created_at')
    search_fields = ('election__title',)


@admin.register(VoterRollEntry)
class VoterRollEntryAdmin(admin.ModelAdmin):
    list_display = ('voter', 'voter_roll', 'status', 'has_voted', 'registered_at')
    list_filter = ('status', 'has_voted')
    search_fields = ('voter__email', 'voter__full_name')
