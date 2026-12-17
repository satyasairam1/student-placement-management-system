"""
Views for public pages, role dashboards, company/job CRUD, automatic eligibility,
job applications, placement results, student verification, and analytics reports.
"""
import json
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST
from accounts.decorators import role_required
from accounts.models import Student, User
from .eligibility import evaluate_eligibility
from .forms import (
    ApplicationApplyForm,
    ApplicationResultUpdateForm,
    CompanyForm,
    JobEligibilityForm,
    JobPostingForm,
    StudentVerificationForm,
)
from .models import Application, Company, JobEligibility, JobPosting, PlacementResult
from .reports import build_placement_report_data, export_report_excel, export_report_pdf


# ---------------------------------------------------------------------------
# Public Pages & Role Dashboard Redirect
# ---------------------------------------------------------------------------

def home_view(request):
    """Public landing page with placement highlights and active open drives."""
    open_jobs = (
        JobPosting.objects.filter(status='open', application_deadline__gte=timezone.localdate())
        .select_related('company', 'eligibility')
        .order_by('-created_at')[:6]
    )
    stats = {
        'total_companies': Company.objects.filter(is_active=True).count(),
        'open_jobs': JobPosting.objects.filter(
            status='open', application_deadline__gte=timezone.localdate()
        ).count(),
        'total_students': Student.objects.count(),
        'total_selections': PlacementResult.objects.filter(result_status='selected').count(),
    }
    return render(request, 'home.html', {'open_jobs': open_jobs, 'stats': stats})


def about_view(request):
    """About page explaining system workflows, roles, and eligibility automation."""
    return render(request, 'about.html')


@login_required
def dashboard_redirect_view(request):
    """Route authenticated users to their role-specific dashboard."""
    if request.user.is_admin_role:
        return redirect('placement:admin_dashboard')
    if request.user.is_officer:
        return redirect('placement:officer_dashboard')
    return redirect('placement:student_dashboard')


# ---------------------------------------------------------------------------
# Role Dashboards
# ---------------------------------------------------------------------------

@role_required('student')
def student_dashboard_view(request):
    student = get_object_or_404(
        Student.objects.select_related('academic_detail'),
        user=request.user,
    )
    today = timezone.localdate()
    available_jobs = (
        JobPosting.objects.filter(status='open', application_deadline__gte=today)
        .select_related('company', 'eligibility')
    )

    eligible_jobs = []
    for job in available_jobs:
        res = evaluate_eligibility(student, job)
        if res.is_eligible:
            eligible_jobs.append((job, res))

    applications = (
        Application.objects.filter(student=student)
        .select_related('job__company', 'placement_result')
        .order_by('-applied_at')
    )
    applied_job_ids = {app.job_id for app in applications}

    selected_apps = [
        app for app in applications
        if app.status == 'selected'
        or (hasattr(app, 'placement_result') and app.placement_result.result_status == 'selected')
    ]

    status_counts = {
        'Applied': applications.filter(status='applied').count(),
        'Shortlisted': applications.filter(status='shortlisted').count(),
        'Interview': applications.filter(status='interview_scheduled').count(),
        'Selected': applications.filter(status='selected').count(),
        'Rejected': applications.filter(status='rejected').count(),
    }

    context = {
        'student': student,
        'total_available_jobs': available_jobs.count(),
        'eligible_jobs_count': len(eligible_jobs),
        'applied_jobs_count': applications.count(),
        'selected_companies_count': len(selected_apps),
        'applications': applications[:8],
        'eligible_jobs': eligible_jobs[:5],
        'applied_job_ids': applied_job_ids,
        'status_chart_labels': json.dumps(list(status_counts.keys())),
        'status_chart_values': json.dumps(list(status_counts.values())),
    }
    return render(request, 'placement/student_dashboard.html', context)


@role_required('officer', 'admin')
def officer_dashboard_view(request):
    report_data = build_placement_report_data()
    total_students = Student.objects.count()
    total_companies = Company.objects.count()
    total_open_jobs = JobPosting.objects.filter(
        status='open', application_deadline__gte=timezone.localdate()
    ).count()
    total_applications = Application.objects.count()
    selected_students_count = PlacementResult.objects.filter(result_status='selected').count()
    pending_verifications = Student.objects.filter(is_verified=False).count()

    recent_applications = (
        Application.objects.select_related('student', 'job__company', 'placement_result')
        .order_by('-applied_at')[:8]
    )

    app_status_breakdown = {
        'Applied': Application.objects.filter(status='applied').count(),
        'Shortlisted': Application.objects.filter(status='shortlisted').count(),
        'Interview': Application.objects.filter(status='interview_scheduled').count(),
        'Selected': Application.objects.filter(status='selected').count(),
        'Rejected': Application.objects.filter(status='rejected').count(),
    }

    dept_labels = [d['branch_code'] for d in report_data['department_rows']]
    dept_placed = [d['placed_students'] for d in report_data['department_rows']]
    dept_total = [d['total_students'] for d in report_data['department_rows']]

    context = {
        'total_students': total_students,
        'total_companies': total_companies,
        'total_open_jobs': total_open_jobs,
        'total_applications': total_applications,
        'selected_students_count': selected_students_count,
        'pending_verifications': pending_verifications,
        'recent_applications': recent_applications,
        'app_status_labels': json.dumps(list(app_status_breakdown.keys())),
        'app_status_values': json.dumps(list(app_status_breakdown.values())),
        'dept_labels': json.dumps(dept_labels),
        'dept_placed': json.dumps(dept_placed),
        'dept_total': json.dumps(dept_total),
    }
    return render(request, 'placement/officer_dashboard.html', context)


@role_required('admin')
def admin_dashboard_view(request):
    report_data = build_placement_report_data()
    summary = report_data['summary']
    total_officers = User.objects.filter(role=User.Role.OFFICER).count()

    dept_labels = [d['branch_code'] for d in report_data['department_rows']]
    dept_pcts = [d['placement_percentage'] for d in report_data['department_rows']]

    company_labels = [c['company_name'] for c in report_data['company_rows'][:8]]
    company_selected = [c['selected_count'] for c in report_data['company_rows'][:8]]

    recent_results = (
        PlacementResult.objects.select_related('application__student', 'application__job__company')
        .order_by('-declared_at')[:6]
    )

    context = {
        'summary': summary,
        'total_officers': total_officers,
        'recent_results': recent_results,
        'dept_labels': json.dumps(dept_labels),
        'dept_pcts': json.dumps(dept_pcts),
        'company_labels': json.dumps(company_labels),
        'company_selected': json.dumps(company_selected),
    }
    return render(request, 'placement/admin_dashboard.html', context)


# ---------------------------------------------------------------------------
# Company Management (Placement Officer & Admin)
# ---------------------------------------------------------------------------

@role_required('officer', 'admin')
def company_list_view(request):
    q = request.GET.get('q', '').strip()
    companies = Company.objects.annotate(jobs_count=Count('job_postings'))
    if q:
        companies = companies.filter(
            Q(name__icontains=q) | Q(industry__icontains=q) | Q(location__icontains=q)
        )
    return render(request, 'placement/company_list.html', {'companies': companies, 'search': q})


@role_required('officer', 'admin')
def company_create_view(request):
    if request.method == 'POST':
        form = CompanyForm(request.POST)
        if form.is_valid():
            company = form.save(commit=False)
            company.created_by = request.user
            company.save()
            messages.success(request, f"Company '{company.name}' added successfully.")
            return redirect('placement:company_list')
    else:
        form = CompanyForm()
    return render(request, 'placement/company_form.html', {'form': form, 'title': 'Add New Company'})


@role_required('officer', 'admin')
def company_edit_view(request, company_id):
    company = get_object_or_404(Company, pk=company_id)
    if request.method == 'POST':
        form = CompanyForm(request.POST, instance=company)
        if form.is_valid():
            form.save()
            messages.success(request, f"Company '{company.name}' updated.")
            return redirect('placement:company_list')
    else:
        form = CompanyForm(instance=company)
    return render(
        request,
        'placement/company_form.html',
        {'form': form, 'company': company, 'title': f'Edit Company: {company.name}'},
    )


@require_POST
@role_required('officer', 'admin')
def company_delete_view(request, company_id):
    company = get_object_or_404(Company, pk=company_id)
    name = company.name
    company.delete()
    messages.info(request, f"Deleted company '{name}'.")
    return redirect('placement:company_list')


# ---------------------------------------------------------------------------
# Job Opportunity & Eligibility Management
# ---------------------------------------------------------------------------

@login_required
def job_list_view(request):
    """List job postings with search/filters; shows automatic eligibility for Students."""
    q = request.GET.get('q', '').strip()
    job_type = request.GET.get('job_type', '').strip()
    status_filter = request.GET.get('status', '').strip()
    eligibility_filter = request.GET.get('eligibility', '').strip()

    jobs_qs = JobPosting.objects.select_related('company', 'eligibility').annotate(
        applicants_count=Count('applications')
    )
    if request.user.is_student:
        jobs_qs = jobs_qs.filter(status='open')
    elif status_filter in ('open', 'closed', 'draft'):
        jobs_qs = jobs_qs.filter(status=status_filter)

    if q:
        jobs_qs = jobs_qs.filter(
            Q(title__icontains=q)
            | Q(company__name__icontains=q)
            | Q(location__icontains=q)
        )
    if job_type:
        jobs_qs = jobs_qs.filter(job_type=job_type)

    student = None
    applied_job_ids = set()
    if request.user.is_student:
        student = get_object_or_404(Student.objects.select_related('academic_detail'), user=request.user)
        applied_job_ids = set(
            Application.objects.filter(student=student).values_list('job_id', flat=True)
        )

    job_entries = []
    for job in jobs_qs:
        elig_result = evaluate_eligibility(student, job) if student else None
        if eligibility_filter == 'eligible' and elig_result and not elig_result.is_eligible:
            continue
        if eligibility_filter == 'ineligible' and elig_result and elig_result.is_eligible:
            continue
        job_entries.append({
            'job': job,
            'eligibility_result': elig_result,
            'already_applied': job.id in applied_job_ids,
        })

    return render(
        request,
        'placement/job_list.html',
        {
            'job_entries': job_entries,
            'search': q,
            'job_type': job_type,
            'status_filter': status_filter,
            'eligibility_filter': eligibility_filter,
            'job_type_choices': JobPosting.JOB_TYPE_CHOICES,
        },
    )


@login_required
def job_detail_view(request, job_id):
    """Show job details, eligibility criteria, and student's automatic check or apply form."""
    job = get_object_or_404(JobPosting.objects.select_related('company', 'eligibility'), pk=job_id)
    student = None
    elig_result = None
    existing_application = None
    apply_form = None

    if request.user.is_student:
        student = get_object_or_404(Student.objects.select_related('academic_detail'), user=request.user)
        elig_result = evaluate_eligibility(student, job)
        existing_application = Application.objects.filter(student=student, job=job).first()
        if elig_result.is_eligible and job.is_open_for_application and existing_application is None:
            apply_form = ApplicationApplyForm(student=student)

    return render(
        request,
        'placement/job_detail.html',
        {
            'job': job,
            'student': student,
            'elig_result': elig_result,
            'existing_application': existing_application,
            'apply_form': apply_form,
        },
    )


@role_required('officer', 'admin')
def job_create_view(request):
    """Create a job posting together with its JobEligibility criteria."""
    if request.method == 'POST':
        job_form = JobPostingForm(request.POST)
        elig_form = JobEligibilityForm(request.POST)
        if job_form.is_valid() and elig_form.is_valid():
            with transaction.atomic():
                job = job_form.save(commit=False)
                job.posted_by = request.user
                job.save()
                elig = elig_form.save(commit=False)
                elig.job = job
                elig.save()
            messages.success(request, f"Job posting '{job.title}' published with eligibility criteria.")
            return redirect('placement:job_detail', job_id=job.id)
    else:
        job_form = JobPostingForm()
        elig_form = JobEligibilityForm()

    return render(
        request,
        'placement/job_form.html',
        {'job_form': job_form, 'elig_form': elig_form, 'title': 'Post New Job Opportunity'},
    )


@role_required('officer', 'admin')
def job_edit_view(request, job_id):
    """Edit job posting and its eligibility criteria."""
    job = get_object_or_404(JobPosting, pk=job_id)
    elig_instance, _ = JobEligibility.objects.get_or_create(job=job)

    if request.method == 'POST':
        job_form = JobPostingForm(request.POST, instance=job)
        elig_form = JobEligibilityForm(request.POST, instance=elig_instance)
        if job_form.is_valid() and elig_form.is_valid():
            with transaction.atomic():
                job_form.save()
                elig_form.save()
            messages.success(request, f"Updated '{job.title}' and its eligibility criteria.")
            return redirect('placement:job_detail', job_id=job.id)
    else:
        job_form = JobPostingForm(instance=job)
        elig_form = JobEligibilityForm(instance=elig_instance)

    return render(
        request,
        'placement/job_form.html',
        {
            'job_form': job_form,
            'elig_form': elig_form,
            'job': job,
            'title': f'Edit Job: {job.title}',
        },
    )


@require_POST
@role_required('officer', 'admin')
def job_delete_view(request, job_id):
    job = get_object_or_404(JobPosting, pk=job_id)
    title = job.title
    job.delete()
    messages.info(request, f"Deleted job posting '{title}'.")
    return redirect('placement:job_list')


@role_required('officer', 'admin')
def job_applicants_view(request, job_id):
    """View applicants AND automatically classify all registered students as Eligible / Ineligible."""
    job = get_object_or_404(JobPosting.objects.select_related('company', 'eligibility'), pk=job_id)
    applications = (
        Application.objects.filter(job=job)
        .select_related('student__academic_detail', 'resume', 'placement_result')
        .order_by('-applied_at')
    )

    eligible_students = []
    ineligible_students = []
    applied_ids = {app.student_id for app in applications}

    for student in Student.objects.select_related('academic_detail', 'user').all():
        res = evaluate_eligibility(student, job)
        entry = {
            'student': student,
            'result': res,
            'has_applied': student.id in applied_ids,
        }
        if res.is_eligible:
            eligible_students.append(entry)
        else:
            ineligible_students.append(entry)

    return render(
        request,
        'placement/job_applicants.html',
        {
            'job': job,
            'applications': applications,
            'eligible_students': eligible_students,
            'ineligible_students': ineligible_students,
        },
    )


# ---------------------------------------------------------------------------
# Student Application Submission & Tracking
# ---------------------------------------------------------------------------

@require_POST
@role_required('student')
def apply_job_view(request, job_id):
    """Process job application after strict server-side eligibility and deadline verification."""
    job = get_object_or_404(JobPosting.objects.select_related('company', 'eligibility'), pk=job_id)
    student = get_object_or_404(Student.objects.select_related('academic_detail'), user=request.user)

    if not job.is_open_for_application:
        messages.error(request, 'This job posting is closed or the application deadline has passed.')
        return redirect('placement:job_detail', job_id=job.id)

    if Application.objects.filter(student=student, job=job).exists():
        messages.warning(request, 'You have already applied for this job posting.')
        return redirect('placement:job_detail', job_id=job.id)

    elig_result = evaluate_eligibility(student, job)
    if not elig_result.is_eligible:
        messages.error(
            request,
            f"You are not eligible for this job: {elig_result.summary_text}",
        )
        return redirect('placement:job_detail', job_id=job.id)

    if not student.resumes.exists():
        messages.warning(request, 'Please upload a PDF or DOCX resume before applying.')
        return redirect('accounts:student_profile')

    form = ApplicationApplyForm(request.POST, student=student)
    if form.is_valid():
        application = form.save(commit=False)
        application.student = student
        application.job = job
        application.status = 'applied'
        application.eligibility_summary = elig_result.summary_text
        application.save()
        messages.success(
            request,
            f"Application submitted successfully for '{job.title}' at {job.company.name}!",
        )
        return redirect('placement:application_list')

    messages.error(request, 'Please select a valid resume to submit your application.')
    return redirect('placement:job_detail', job_id=job.id)


@login_required
def application_list_view(request):
    """Students see their own applications & results; Officers/Admins see & filter all applications."""
    status_filter = request.GET.get('status', '').strip()
    search = request.GET.get('q', '').strip()

    apps = Application.objects.select_related(
        'student__academic_detail',
        'job__company',
        'resume',
        'placement_result',
    )

    if request.user.is_student:
        student = get_object_or_404(Student, user=request.user)
        apps = apps.filter(student=student)
    else:
        if search:
            apps = apps.filter(
                Q(student__roll_number__icontains=search)
                | Q(student__full_name__icontains=search)
                | Q(job__title__icontains=search)
                | Q(job__company__name__icontains=search)
            )

    if status_filter:
        apps = apps.filter(status=status_filter)

    return render(
        request,
        'placement/application_list.html',
        {
            'applications': apps,
            'status_filter': status_filter,
            'search': search,
            'status_choices': Application.STATUS_CHOICES,
        },
    )


@role_required('officer', 'admin')
def application_update_view(request, application_id):
    """Placement Officer / Admin updates application status & declares placement result."""
    application = get_object_or_404(
        Application.objects.select_related('student__academic_detail', 'job__company', 'resume'),
        pk=application_id,
    )
    existing_result = getattr(application, 'placement_result', None)

    if request.method == 'POST':
        form = ApplicationResultUpdateForm(request.POST)
        if form.is_valid():
            with transaction.atomic():
                app_status = form.cleaned_data['application_status']
                res_status = form.cleaned_data['result_status']

                # Synchronize application status if final placement result is selected/rejected
                if res_status == 'selected':
                    app_status = 'selected'
                elif res_status == 'rejected':
                    app_status = 'rejected'

                application.status = app_status
                application.save(update_fields=['status', 'updated_at'])

                if res_status:
                    PlacementResult.objects.update_or_create(
                        application=application,
                        defaults={
                            'result_status': res_status,
                            'offered_package_lpa': (
                                form.cleaned_data['offered_package_lpa']
                                if form.cleaned_data['offered_package_lpa'] is not None
                                else (application.job.package_lpa if res_status == 'selected' else None)
                            ),
                            'interview_round': form.cleaned_data['interview_round'],
                            'interview_date': form.cleaned_data['interview_date'],
                            'remarks': form.cleaned_data['remarks'],
                            'updated_by': request.user,
                        },
                    )

            messages.success(
                request,
                f"Updated status for {application.student.full_name} ({application.job.title}).",
            )
            return redirect('placement:application_list')
    else:
        initial = {
            'application_status': application.status,
            'result_status': existing_result.result_status if existing_result else '',
            'offered_package_lpa': (
                existing_result.offered_package_lpa
                if existing_result and existing_result.offered_package_lpa is not None
                else application.job.package_lpa
            ),
            'interview_round': existing_result.interview_round if existing_result else '',
            'interview_date': existing_result.interview_date if existing_result else None,
            'remarks': existing_result.remarks if existing_result else '',
        }
        form = ApplicationResultUpdateForm(initial=initial)

    return render(
        request,
        'placement/application_update.html',
        {'application': application, 'form': form, 'existing_result': existing_result},
    )


# ---------------------------------------------------------------------------
# Student Directory & Verification (Placement Officer & Admin)
# ---------------------------------------------------------------------------

@role_required('officer', 'admin')
def student_list_view(request):
    q = request.GET.get('q', '').strip()
    branch = request.GET.get('branch', '').strip()
    verified = request.GET.get('verified', '').strip()

    students = Student.objects.select_related('user', 'academic_detail').prefetch_related('skills', 'resumes')
    if q:
        students = students.filter(
            Q(roll_number__icontains=q)
            | Q(full_name__icontains=q)
            | Q(user__email__icontains=q)
        )
    if branch:
        students = students.filter(branch=branch)
    if verified == 'yes':
        students = students.filter(is_verified=True)
    elif verified == 'no':
        students = students.filter(is_verified=False)

    return render(
        request,
        'placement/student_list.html',
        {
            'students': students,
            'search': q,
            'branch': branch,
            'verified': verified,
            'branch_choices': Student.BRANCH_CHOICES,
        },
    )


@role_required('officer', 'admin')
def student_detail_view(request, student_id):
    student = get_object_or_404(
        Student.objects.select_related('user', 'academic_detail', 'verified_by')
        .prefetch_related('skills', 'resumes', 'applications__job__company', 'applications__placement_result'),
        pk=student_id,
    )
    if request.method == 'POST':
        form = StudentVerificationForm(request.POST, instance=student)
        if form.is_valid():
            obj = form.save(commit=False)
            if obj.is_verified:
                obj.verified_by = request.user
                obj.verified_at = timezone.now()
            else:
                obj.verified_by = None
                obj.verified_at = None
            obj.save()
            status_msg = 'verified' if obj.is_verified else 'marked as unverified'
            messages.success(request, f"Student {student.full_name} {status_msg}.")
            return redirect('placement:student_detail', student_id=student.id)
    else:
        form = StudentVerificationForm(instance=student)

    return render(
        request,
        'placement/student_detail.html',
        {'student': student, 'form': form},
    )


# ---------------------------------------------------------------------------
# Reports & Analytics + PDF / Excel Export
# ---------------------------------------------------------------------------

@role_required('officer', 'admin')
def reports_view(request):
    report_data = build_placement_report_data()
    dept_labels = [d['branch_code'] for d in report_data['department_rows']]
    dept_placed = [d['placed_students'] for d in report_data['department_rows']]
    dept_pcts = [d['placement_percentage'] for d in report_data['department_rows']]

    comp_labels = [c['company_name'] for c in report_data['company_rows'][:10]]
    comp_selected = [c['selected_count'] for c in report_data['company_rows'][:10]]

    return render(
        request,
        'placement/reports.html',
        {
            'report': report_data,
            'dept_labels': json.dumps(dept_labels),
            'dept_placed': json.dumps(dept_placed),
            'dept_pcts': json.dumps(dept_pcts),
            'comp_labels': json.dumps(comp_labels),
            'comp_selected': json.dumps(comp_selected),
        },
    )


@role_required('officer', 'admin')
def export_reports_pdf_view(request):
    report_data = build_placement_report_data()
    return export_report_pdf(report_data)


@role_required('officer', 'admin')
def export_reports_excel_view(request):
    report_data = build_placement_report_data()
    return export_report_excel(report_data)
