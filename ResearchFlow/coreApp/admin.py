from django.contrib import admin
from .models import UserFeedback

# Register your models here.

@admin.register(UserFeedback)
class UserFeedbackAdmin(admin.ModelAdmin):
    list_display = ("rating", "research_topic", "created_at")
    list_filter = ("rating", "created_at")
    search_fields = ("improvement_notes", "research_topic")