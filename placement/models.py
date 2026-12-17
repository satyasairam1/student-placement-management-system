"""
Database models for Companies, Job_Postings, Job_Eligibility, Applications,
and Placement_Results.
"""
from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.utils import timezone
from accounts.models import Resume, Student


class Company(models.Model):
    """Recruiting company registered in the placement portal."""

    name = models.CharField(max_length=150, unique=True)
    industry = models.CharField(max_length=100)
    website = models.URLField(blank=True)
    location = models.CharField(max_length=120)
    hr_name = models.CharField(max_length=100)
    hr_email = models.EmailField()
    hr_phone = models.CharField(max_length=20, blank=True)
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='created_companies',
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'companies'
        verbose_name_plural = 'Companies'
        ordering = ['name']

    def __str__(self):
        return f"{self.name} ({self.location})"


class JobPosting(models.Model):
    """Job opportunity announced by a Company."""

    JOB_TYPE_CHOICES = [
        ('Full-Time', 'Full-Time'),
        ('Internship', 'Internship'),
        ('Internship + PPO', 'Internship + PPO'),
    ]

    STATUS_CHOICES = [
        ('open', 'Open'),
        ('closed', 'Closed'),
        ('draft', 'Draft'),
    ]

    company = models.ForeignKey(
        Company,
        on_delete=models.CASCADE,
        related_name='job_postings',
    )
    title = models.CharField(max_length=150)
    job_type = models.CharField(max_length=30, choices=JOB_TYPE_CHOICES, default='Full-Time')
    description = models.TextField()
    location = models.CharField(max_length=120)
    package_lpa = models.DecimalField(
        max_digits=6,
        decimal_places=2,
        validators=[MinValueValidator(0)],
        help_text='Annual compensation package in LPA',
    )
    vacancies = models.PositiveIntegerField(default=1, validators=[MinValueValidator(1)])
    application_deadline = models.DateField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='open')
    posted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='posted_jobs',
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'job_postings'
        ordering = ['-created_at']

    @property
    def is_open_for_application(self):
        return self.status == 'open' and self.application_deadline >= timezone.localdate()

    def __str__(self):
        return f"{self.title} at {self.company.name}"


class JobEligibility(models.Model):
    """Eligibility criteria configured by Placement Officers for a JobPosting."""

    job = models.OneToOneField(
        JobPosting,
        on_delete=models.CASCADE,
        related_name='eligibility',
    )
    min_cgpa = models.DecimalField(
        max_digits=4,
        decimal_places=2,
        default=6.00,
        validators=[MinValueValidator(0), MaxValueValidator(10)],
    )
    min_tenth_percentage = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=60.00,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
    )
    min_twelfth_percentage = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=60.00,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
    )
    max_backlogs = models.PositiveIntegerField(default=0)
    allowed_branches = models.CharField(
        max_length=255,
        blank=True,
        help_text='Comma-separated branch codes (e.g., CSE,IT). Leave blank for all branches.',
    )
    allowed_batch_years = models.CharField(
        max_length=100,
        blank=True,
        help_text='Comma-separated batch years (e.g., 2026). Leave blank for all batches.',
    )
    require_verified_profile = models.BooleanField(default=False)
    required_skills = models.CharField(
        max_length=255,
        blank=True,
        help_text='Recommended skills (comma-separated).',
    )

    class Meta:
        db_table = 'job_eligibility'
        verbose_name_plural = 'Job Eligibility Criteria'

    @property
    def allowed_branches_list(self):
        if not self.allowed_branches:
            return []
        return [b.strip().upper() for b in self.allowed_branches.split(',') if b.strip()]

    @property
    def allowed_branch_labels(self):
        branch_map = dict(Student.BRANCH_CHOICES)
        codes = self.allowed_branches_list
        if not codes:
            return ['All Branches']
        return [branch_map.get(code, code) for code in codes]

    @property
    def allowed_batch_years_list(self):
        if not self.allowed_batch_years:
            return []
        return [y.strip() for y in self.allowed_batch_years.split(',') if y.strip()]

    @property
    def required_skills_list(self):
        if not self.required_skills:
            return []
        return [s.strip() for s in self.required_skills.split(',') if s.strip()]

    def __str__(self):
        return f"Eligibility for {self.job.title} (CGPA >= {self.min_cgpa})"


class Application(models.Model):
    """Student job application record."""

    STATUS_CHOICES = [
        ('applied', 'Applied'),
        ('shortlisted', 'Shortlisted'),
        ('interview_scheduled', 'Interview Scheduled'),
        ('selected', 'Selected'),
        ('rejected', 'Rejected'),
        ('withdrawn', 'Withdrawn'),
    ]

    student = models.ForeignKey(
        Student,
        on_delete=models.CASCADE,
        related_name='applications',
    )
    job = models.ForeignKey(
        JobPosting,
        on_delete=models.CASCADE,
        related_name='applications',
    )
    resume = models.ForeignKey(
        Resume,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='applications',
    )
    status = models.CharField(max_length=30, choices=STATUS_CHOICES, default='applied')
    cover_note = models.TextField(blank=True)
    eligibility_summary = models.TextField(blank=True)
    applied_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'applications'
        unique_together = ('student', 'job')
        ordering = ['-applied_at']

    def __str__(self):
        return f"{self.student.roll_number} -> {self.job.title} ({self.get_status_display()})"


class PlacementResult(models.Model):
    """Official interview and placement selection outcome for an Application."""

    RESULT_CHOICES = [
        ('selected', 'Selected'),
        ('rejected', 'Rejected'),
        ('on_hold', 'On Hold'),
    ]

    application = models.OneToOneField(
        Application,
        on_delete=models.CASCADE,
        related_name='placement_result',
    )
    result_status = models.CharField(max_length=20, choices=RESULT_CHOICES)
    offered_package_lpa = models.DecimalField(
        max_digits=6,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[MinValueValidator(0)],
    )
    interview_round = models.CharField(max_length=100, blank=True)
    interview_date = models.DateField(null=True, blank=True)
    remarks = models.TextField(blank=True)
    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='declared_results',
    )
    declared_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'placement_results'
        ordering = ['-declared_at']

    def __str__(self):
        return f"{self.application.student.roll_number} - {self.get_result_status_display()}"
