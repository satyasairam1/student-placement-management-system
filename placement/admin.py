from django.contrib import admin
from .models import Application, Company, JobEligibility, JobPosting, PlacementResult


class JobEligibilityInline(admin.StackedInline):
    model = JobEligibility
    extra = 0


@admin.register(Company)
class CompanyAdmin(admin.ModelAdmin):
    list_display = ('name', 'industry', 'location', 'hr_name', 'hr_email', 'is_active')
    list_filter = ('industry', 'is_active')
    search_fields = ('name', 'location', 'hr_name')


@admin.register(JobPosting)
class JobPostingAdmin(admin.ModelAdmin):
    list_display = ('title', 'company', 'job_type', 'package_lpa', 'vacancies', 'application_deadline', 'status')
    list_filter = ('status', 'job_type', 'company')
    search_fields = ('title', 'company__name')
    inlines = [JobEligibilityInline]


@admin.register(Application)
class ApplicationAdmin(admin.ModelAdmin):
    list_display = ('student', 'job', 'status', 'applied_at')
    list_filter = ('status', 'job__company')
    search_fields = ('student__roll_number', 'student__full_name', 'job__title')


@admin.register(PlacementResult)
class PlacementResultAdmin(admin.ModelAdmin):
    list_display = ('application', 'result_status', 'offered_package_lpa', 'declared_at')
    list_filter = ('result_status',)
