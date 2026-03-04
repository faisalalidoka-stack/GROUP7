from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import (
    CustomUser, InternshipPlacement, WeeklyLog,
    SupervisorReview, EvaluationCriteria, Evaluation
)

@admin.register(CustomUser)
class CustomUserAdmin(UserAdmin):
    list_display  = ('email', 'first_name', 'last_name', 'role', 'is_active')
    list_filter   = ('role', 'is_active')
    search_fields = ('email', 'first_name', 'last_name')
    ordering      = ('email',)
    fieldsets = UserAdmin.fieldsets + (
        ('ILES Info', {'fields': ('role', 'phone_number', 'department')}),
    )

@admin.register(InternshipPlacement)
class PlacementAdmin(admin.ModelAdmin):
    list_display  = ('student', 'company_name', 'start_date', 'end_date', 'is_active')
    list_filter   = ('is_active',)
    search_fields = ('student__email', 'company_name')

@admin.register(WeeklyLog)
class WeeklyLogAdmin(admin.ModelAdmin):
    list_display  = ('placement', 'week_number', 'status', 'submitted_at')
    list_filter   = ('status',)
    search_fields = ('placement__student__email',)

@admin.register(SupervisorReview)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ('log', 'reviewer', 'approved', 'reviewed_at')
    list_filter  = ('approved',)

@admin.register(EvaluationCriteria)
class CriteriaAdmin(admin.ModelAdmin):
    list_display = ('name', 'weight')

@admin.register(Evaluation)
class EvaluationAdmin(admin.ModelAdmin):
    list_display  = ('placement', 'criteria', 'score', 'weighted_score', 'evaluated_at')
    search_fields = ('placement__student__email',)
