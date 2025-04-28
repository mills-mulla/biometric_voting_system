# elections/models.py
from django.db import models
from voters.models import Voter
from django.core.exceptions import ValidationError

class Candidate(models.Model):
    POSITION_CHOICES = [
        ('president', 'President'),
        ('vice president', 'Vice President'),
        ('secretary', 'Secretary'),
        ('treasurer', 'Treasurer'),
        # Add more as needed
    ]

    REGION_CHOICES = [
        ('north', 'North'),
        ('south', 'South'),
        ('east', 'East'),
        ('west', 'West'),
        ('central', 'Central'),
        # Customize based on your country's or organization's regions
    ]

    name = models.CharField(max_length=100)
    party = models.CharField(max_length=100)
    position = models.CharField(max_length=50, choices=POSITION_CHOICES)
    region = models.CharField(max_length=50, choices=REGION_CHOICES)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    bio = models.TextField(blank=True, null=True)
    image = models.ImageField(upload_to='candidates/', blank=True, null=True)
    age = models.PositiveIntegerField(null=True, blank=True)
    qualification = models.CharField(max_length=255, blank=True, null=True)
    experience_years = models.PositiveIntegerField(null=True, blank=True)
    contact_email = models.EmailField(blank=True, null=True)
    manifesto = models.TextField(blank=True, null=True)  # candidate's vision/plan

    def __str__(self):
        return f"{self.name} ({self.party}) - {self.get_position_display()}"

    class Meta:
        ordering = ['position', 'name']
        verbose_name_plural = "Candidates"

class Vote(models.Model):
    voter = models.ForeignKey(Voter, on_delete=models.CASCADE, related_name='votes',null=True,blank=True)
    candidate = models.ForeignKey(Candidate, on_delete=models.CASCADE, related_name='votes')
    position = models.CharField(max_length=50)  # Store position explicitly
    timestamp = models.DateTimeField(auto_now_add=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    location = models.CharField(max_length=100, blank=True, null=True)
    device_info = models.CharField(max_length=200, blank=True, null=True)
    
    def save(self, *args, **kwargs):
        if Vote.objects.filter(voter=self.voter, position=self.position).exists():
            raise ValidationError(f"You have already voted for the {self.position} position.")
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.voter.name} voted for {self.candidate.name} ({self.position})"

    class Meta:
        unique_together = ('voter', 'position')  # One vote per position per voter

