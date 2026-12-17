"""
Database models for Users, Students, Academic_Details, Skills, and Resumes.
"""
import os
import uuid
import zipfile
from django.conf import settings
from django.contrib.auth.models import AbstractUser
from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


def validate_resume_file(uploaded_file):
    """Validate that uploaded resume is a genuine PDF or DOCX within 5 MB."""
    max_bytes = 5 * 1024 * 1024
    if uploaded_file.size > max_bytes:
        raise ValidationError('Resume file size must not exceed 5 MB.')

    ext = os.path.splitext(uploaded_file.name)[1].lower()
    if ext not in ('.pdf', '.docx'):
        raise ValidationError('Only PDF (.pdf) and Word (.docx) files are allowed.')

    # Inspect file header magic bytes to prevent disguised uploads
    pos = uploaded_file.tell()
    uploaded_file.seek(0)
    header = uploaded_file.read(8)
    uploaded_file.seek(pos)

    if ext == '.pdf' and not header.startswith(b'%PDF-'):
        raise ValidationError('Invalid PDF file content.')
    if ext == '.docx':
        if not header.startswith(b'PK'):
            raise ValidationError('Invalid DOCX file content.')
        try:
            uploaded_file.seek(0)
            with zipfile.ZipFile(uploaded_file) as zf:
                if 'word/document.xml' not in zf.namelist():
                    raise ValidationError('Uploaded DOCX file is missing document content.')
        except zipfile.BadZipFile as exc:
            raise ValidationError('Corrupted or invalid DOCX archive.') from exc
        finally:
            uploaded_file.seek(pos)


def resume_upload_path(instance, filename):
    """Store uploaded resumes with randomized safe filenames grouped by student."""
    ext = os.path.splitext(filename)[1].lower()
    safe_name = f"{uuid.uuid4().hex}{ext}"
    return f"resumes/student_{instance.student_id}/{safe_name}"


class User(AbstractUser):
    """Custom user model supporting Student, Placement Officer, and Admin roles."""

    class Role(models.TextChoices):
        STUDENT = 'student', 'Student'
        OFFICER = 'officer', 'Placement Officer'
        ADMIN = 'admin', 'Administrator'

    email = models.EmailField(unique=True)
    role = models.CharField(max_length=20, choices=Role.choices, default=Role.STUDENT)
    phone = models.CharField(max_length=15, blank=True)

    class Meta:
        db_table = 'users'
        ordering = ['-date_joined']

    def save(self, *args, **kwargs):
        if self.is_superuser:
            self.role = self.Role.ADMIN
        super().save(*args, **kwargs)

    @property
    def is_student(self):
        return self.role == self.Role.STUDENT

    @property
    def is_officer(self):
        return self.role == self.Role.OFFICER

    @property
    def is_admin_role(self):
        return self.role == self.Role.ADMIN or self.is_superuser

    def __str__(self):
        return f"{self.get_full_name() or self.username} ({self.get_role_display()})"


class Student(models.Model):
    """Student personal profile linked 1-to-1 with User."""

    BRANCH_CHOICES = [
        ('CSE', 'Computer Science & Engineering'),
        ('IT', 'Information Technology'),
        ('ECE', 'Electronics & Communication Engineering'),
        ('EEE', 'Electrical & Electronics Engineering'),
        ('ME', 'Mechanical Engineering'),
        ('CE', 'Civil Engineering'),
        ('AI_DS', 'Artificial Intelligence & Data Science'),
        ('MCA', 'Master of Computer Applications'),
    ]

    GENDER_CHOICES = [
        ('Male', 'Male'),
        ('Female', 'Female'),
        ('Other', 'Other'),
    ]

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='student_profile',
    )
    roll_number = models.CharField(max_length=30, unique=True)
    full_name = models.CharField(max_length=120)
    branch = models.CharField(max_length=20, choices=BRANCH_CHOICES)
    batch_year = models.PositiveIntegerField(
        default=2026,
        validators=[MinValueValidator(2000), MaxValueValidator(2100)],
    )
    gender = models.CharField(max_length=15, choices=GENDER_CHOICES, blank=True)
    date_of_birth = models.DateField(null=True, blank=True)
    phone = models.CharField(max_length=15, blank=True)
    address = models.TextField(blank=True)
    linkedin_url = models.URLField(blank=True)
    github_url = models.URLField(blank=True)
    is_verified = models.BooleanField(default=False)
    verification_notes = models.TextField(blank=True)
    verified_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='verified_students',
    )
    verified_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'students'
        ordering = ['roll_number']

    @property
    def primary_resume(self):
        return self.resumes.filter(is_primary=True).first() or self.resumes.first()

    @property
    def has_academic_details(self):
        return hasattr(self, 'academic_detail')

    def __str__(self):
        return f"{self.roll_number} - {self.full_name}"


class AcademicDetail(models.Model):
    """Academic performance records for a Student."""

    student = models.OneToOneField(
        Student,
        on_delete=models.CASCADE,
        related_name='academic_detail',
    )
    tenth_percentage = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
    )
    twelfth_percentage = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
    )
    diploma_percentage = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
    )
    btech_qualification = models.CharField(
        max_length=120,
        default='B.Tech',
        blank=True,
        verbose_name='B.Tech Qualification',
    )
    cgpa = models.DecimalField(
        max_digits=4,
        decimal_places=2,
        validators=[MinValueValidator(0), MaxValueValidator(10)],
        verbose_name='B.Tech CGPA',
    )
    btech_percentage = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
        verbose_name='B.Tech Percentage (%)',
    )
    active_backlogs = models.PositiveIntegerField(default=0)
    backlog_history = models.PositiveIntegerField(default=0)
    graduation_year = models.PositiveIntegerField(
        default=2026,
        validators=[MinValueValidator(2000), MaxValueValidator(2100)],
    )
    college_name = models.CharField(max_length=200, default='Institute of Engineering & Technology')
    university = models.CharField(max_length=200, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'academic_details'

    def clean(self):
        if self.twelfth_percentage is None and self.diploma_percentage is None:
            raise ValidationError('Provide either 12th Percentage or Diploma Percentage.')

    def __str__(self):
        return f"{self.student.roll_number} (CGPA: {self.cgpa})"


class Skill(models.Model):
    """Technical and communication skills added by a Student."""

    CATEGORY_CHOICES = [
        ('technical', 'Technical Skill'),
        ('communication', 'Communication Skill'),
        ('soft', 'Soft / Leadership Skill'),
    ]

    PROFICIENCY_CHOICES = [
        ('beginner', 'Beginner'),
        ('intermediate', 'Intermediate'),
        ('advanced', 'Advanced'),
        ('expert', 'Expert'),
    ]

    student = models.ForeignKey(
        Student,
        on_delete=models.CASCADE,
        related_name='skills',
    )
    skill_name = models.CharField(max_length=80)
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES, default='technical')
    proficiency = models.CharField(max_length=20, choices=PROFICIENCY_CHOICES, default='intermediate')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'skills'
        unique_together = ('student', 'skill_name')
        ordering = ['category', 'skill_name']

    def __str__(self):
        return f"{self.skill_name} ({self.get_proficiency_display()})"


class Resume(models.Model):
    """Resume files (PDF/DOCX) uploaded by Students."""

    student = models.ForeignKey(
        Student,
        on_delete=models.CASCADE,
        related_name='resumes',
    )
    title = models.CharField(max_length=120)
    file = models.FileField(
        upload_to=resume_upload_path,
        validators=[validate_resume_file],
    )
    original_filename = models.CharField(max_length=255)
    file_size = models.PositiveIntegerField(default=0)
    is_primary = models.BooleanField(default=True)
    uploaded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'resumes'
        ordering = ['-is_primary', '-uploaded_at']

    def save(self, *args, **kwargs):
        if self.file and not self.original_filename:
            self.original_filename = os.path.basename(self.file.name)
        if self.file:
            try:
                self.file_size = self.file.size
            except Exception:
                pass
        super().save(*args, **kwargs)
        if self.is_primary:
            Resume.objects.filter(student=self.student).exclude(pk=self.pk).update(is_primary=False)

    @property
    def file_size_kb(self):
        return round(self.file_size / 1024, 1) if self.file_size else 0

    def __str__(self):
        return f"{self.student.roll_number} - {self.title}"
