from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator

# Create your models here.

class UserFeedback(models.Model):
    rating = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(5)]
    )
    improvement_notes = models.TextField(blank=True, null=True)
    research_topic = models.CharField(max_length=255, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.rating}/5 - {self.research_topic or 'General'} ({self.created_at:%Y-%m-%d})"