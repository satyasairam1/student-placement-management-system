from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from .models import AcademicDetail, Resume, Skill, Student, User


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = ('username', 'email', 'first_name', 'last_name', 'role', 'is_active')
    list_filter = ('role', 'is_active', 'is_staff')
    fieldsets = BaseUserAdmin.fieldsets + (
        ('Placement System Role', {'fields': ('role', 'phone')}),
    )


@admin.register(Student)
class StudentAdmin(admin.ModelAdmin):
    list_display = ('roll_number', 'full_name', 'branch', 'batch_year', 'is_verified')
    list_filter = ('branch', 'batch_year', 'is_verified')
    search_fields = ('roll_number', 'full_name', 'user__email')


@admin.register(AcademicDetail)
class AcademicDetailAdmin(admin.ModelAdmin):
    list_display = ('student', 'btech_qualification', 'cgpa', 'btech_percentage', 'tenth_percentage', 'twelfth_percentage', 'active_backlogs')
    search_fields = ('student__roll_number', 'student__full_name', 'btech_qualification')


@admin.register(Skill)
class SkillAdmin(admin.ModelAdmin):
    list_display = ('student', 'skill_name', 'category', 'proficiency')
    list_filter = ('category', 'proficiency')


@admin.register(Resume)
class ResumeAdmin(admin.ModelAdmin):
    list_display = ('student', 'title', 'original_filename', 'is_primary', 'uploaded_at')
