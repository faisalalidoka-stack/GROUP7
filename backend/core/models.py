from django.contrib.auth.models import AbstractUser
from django.db import models
from django.utils import timezone


# 
#  1. CUSTOM USER (replaces Django's default)
# 
class CustomUser(AbstractUser):
    class Role(models.TextChoices):
        STUDENT              = 'student',              'Student Intern'
        WORKPLACE_SUPERVISOR = 'workplace_supervisor', 'Workplace Supervisor'
        ACADEMIC_SUPERVISOR  = 'academic_supervisor',  'Academic Supervisor'
        ADMIN                = 'admin',                'Internship Administrator'

    role         = models.CharField(max_length=30, choices=Role.choices, default=Role.STUDENT)
    phone_number = models.CharField(max_length=20, blank=True, null=True)
    department   = models.CharField(max_length=100, blank=True, null=True)
    email        = models.EmailField(unique=True)

    USERNAME_FIELD  = 'email'
    REQUIRED_FIELDS = ['username', 'first_name', 'last_name']

    def __str__(self):
        return f"{self.get_full_name()} ({self.get_role_display()})"

    @property
    def is_student(self):               return self.role == self.Role.STUDENT
    @property
    def is_workplace_supervisor(self):  return self.role == self.Role.WORKPLACE_SUPERVISOR
    @property
    def is_academic_supervisor(self):   return self.role == self.Role.ACADEMIC_SUPERVISOR
    @property
    def is_iles_admin(self):            return self.role == self.Role.ADMIN


# 
#  2. INTERNSHIP PLACEMENT
# 
class InternshipPlacement(models.Model):
    student              = models.OneToOneField(CustomUser, on_delete=models.CASCADE, related_name='placement', limit_choices_to={'role': 'student'})
    workplace_supervisor = models.ForeignKey(CustomUser, on_delete=models.SET_NULL, null=True, blank=True, related_name='supervised_placements', limit_choices_to={'role': 'workplace_supervisor'})
    academic_supervisor  = models.ForeignKey(CustomUser, on_delete=models.SET_NULL, null=True, blank=True, related_name='academic_placements', limit_choices_to={'role': 'academic_supervisor'})
    company_name         = models.CharField(max_length=200)
    company_address      = models.TextField()
    start_date           = models.DateField()
    end_date             = models.DateField()
    is_active            = models.BooleanField(default=True)
    created_at           = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.student.get_full_name()} @ {self.company_name}"

    def clean(self):
        from django.core.exceptions import ValidationError
        if self.start_date and self.end_date and self.start_date >= self.end_date:
            raise ValidationError("End date must be after start date.")


# ─────────────────────────────────────────────
#  3. WEEKLY LOGBOOK
# ─────────────────────────────────────────────
class WeeklyLog(models.Model):
    class Status(models.TextChoices):
        DRAFT     = 'draft',     'Draft'
        SUBMITTED = 'submitted', 'Submitted'
        REVIEWED  = 'reviewed',  'Reviewed'
        APPROVED  = 'approved',  'Approved'

    placement    = models.ForeignKey(InternshipPlacement, on_delete=models.CASCADE, related_name='logs')
    week_number  = models.PositiveIntegerField()
    activities   = models.TextField(help_text='What did you do this week?')
    challenges   = models.TextField(blank=True)
    learnings    = models.TextField(blank=True)
    status       = models.CharField(max_length=20, choices=Status.choices, default=Status.DRAFT)
    submitted_at = models.DateTimeField(null=True, blank=True)
    created_at   = models.DateTimeField(auto_now_add=True)
    updated_at   = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ('placement', 'week_number')
        ordering = ['week_number']

    def __str__(self):
        return f"Week {self.week_number} — {self.placement.student.get_full_name()} [{self.status}]"

    def submit(self):
        if self.status == self.Status.DRAFT:
            self.status = self.Status.SUBMITTED
            self.submitted_at = timezone.now()
            self.save()


# ─────────────────────────────────────────────
#  4. SUPERVISOR REVIEW
# ─────────────────────────────────────────────
class SupervisorReview(models.Model):
    log      = models.OneToOneField(WeeklyLog, on_delete=models.CASCADE, related_name='review')
    reviewer = models.ForeignKey(CustomUser, on_delete=models.SET_NULL, null=True, related_name='reviews')
    comments = models.TextField()
    approved = models.BooleanField(default=False)
    reviewed_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        status = "Approved" if self.approved else "Rejected"
        return f"Review for {self.log} — {status}"

    def save(self, *args, **kwargs):
        # Auto-update the log status when review is saved
        super().save(*args, **kwargs)
        self.log.status = WeeklyLog.Status.APPROVED if self.approved else WeeklyLog.Status.REVIEWED
        self.log.save()


# ─────────────────────────────────────────────
#  5. EVALUATION CRITERIA
# ─────────────────────────────────────────────
class EvaluationCriteria(models.Model):
    name        = models.CharField(max_length=100)   # e.g. "Workplace Performance"
    weight      = models.DecimalField(max_digits=5, decimal_places=2)  # e.g. 40.00 (%)
    description = models.TextField(blank=True)

    class Meta:
        verbose_name_plural = 'Evaluation Criteria'

    def __str__(self):
        return f"{self.name} ({self.weight}%)"


# ─────────────────────────────────────────────
#  6. EVALUATION
# ─────────────────────────────────────────────
class Evaluation(models.Model):
    placement   = models.ForeignKey(InternshipPlacement, on_delete=models.CASCADE, related_name='evaluations')
    evaluator   = models.ForeignKey(CustomUser, on_delete=models.SET_NULL, null=True, related_name='given_evaluations')
    criteria    = models.ForeignKey(EvaluationCriteria, on_delete=models.CASCADE)
    score       = models.DecimalField(max_digits=5, decimal_places=2)   # raw score out of 100
    weighted_score = models.DecimalField(max_digits=5, decimal_places=2, editable=False, default=0)
    comments    = models.TextField(blank=True)
    evaluated_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('placement', 'criteria')
        ordering = ['-evaluated_at']

    def __str__(self):
        return f"{self.placement.student.get_full_name()} — {self.criteria.name}: {self.score}"

    def save(self, *args, **kwargs):
        # Auto-compute weighted score before saving
        self.weighted_score = (self.score * self.criteria.weight) / 100
        super().save(*args, **kwargs)
