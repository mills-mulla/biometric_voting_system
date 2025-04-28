from django.db import models
from django.core.exceptions import ValidationError
import json
import base64
import logging

logger = logging.getLogger(__name__)

class Voter(models.Model):
    name = models.CharField(max_length=100)
    national_id = models.CharField(max_length=20, unique=True)
    fingerprint_data = models.BinaryField()  # Store fingerprint template
    facial_data = models.BinaryField()       # Store facial recognition data
    has_voted = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    last_updated = models.DateTimeField(auto_now=True)

    def clean(self):
        """Validate national ID format"""
        if not self.national_id.isdigit() or len(self.national_id) != 8:
            raise ValidationError("National ID must be 8 digits")

    def set_facial_data(self, facial_data_str):
        """Convert and store facial recognition data"""
        logger.info(f"Received facial data: {facial_data_str}")
        try:
            # Convert JSON string to a list
            descriptor = json.loads(facial_data_str)
            
            if not isinstance(descriptor, list):
                raise ValueError("Invalid facial data format")
            
            # Validate that each element in the descriptor is a float
            for value in descriptor:
                if not isinstance(value, (int, float)):
                    raise ValueError("Facial data must contain only numeric values")
            
            # Convert list of floats to bytes (scaling them to byte range)
            self.facial_data = bytes([int(round(min(1, max(0, float(x))) * 255)) for x in descriptor])

        except Exception as e:
            logger.error(f"Facial data conversion error: {str(e)}")
            raise ValidationError("Invalid facial data format")

    def get_facial_data(self):
        """Retrieve and convert facial data"""
        if self.facial_data:
            try:
                # Convert bytes back to float array
                return [x/255 for x in self.facial_data]
            except Exception as e:
                logger.error(f"Facial data retrieval error: {str(e)}")
        return None

    def set_fingerprint_data(self, fingerprint_str):
        """Store fingerprint data (example implementation)"""
        
        try:
            self.fingerprint_data = base64.b64decode(fingerprint_str)
        except Exception as e:
            logger.error(f"Fingerprint conversion error: {str(e)}")
            raise ValidationError("Invalid fingerprint data")

    def get_fingerprint_data(self):
        """Retrieve fingerprint data (example implementation)"""
        if self.fingerprint_data:
            return base64.b64encode(self.fingerprint_data).decode('utf-8')
        return None

    def __str__(self):
        return f"{self.name} ({self.national_id})"

    class Meta:
        indexes = [
            models.Index(fields=['national_id']),
            models.Index(fields=['has_voted']),
        ]
        verbose_name = "Voter"
        verbose_name_plural = "Voters"