"""Views for authentication, student profile management, resumes, and admin user control."""
import os
from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.db import IntegrityError
from django.db.models import Q
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST
from .decorators import role_required
from .forms import (
    AcademicDetailForm,
    LoginForm,
    OfficerCreateForm,
    ResumeUploadForm,
    SkillForm,
    StudentProfileForm,
    StudentRegistrationForm,
)
from .models import AcademicDetail, Resume, Skill, Student, User


def register_view(request):
    """Student self-registration view."""
    if request.user.is_authenticated:
        return redirect('placement:dashboard_redirect')

    if request.method == 'POST':
        form = StudentRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(
                request,
                'Registration successful! Complete your academic profile and upload your resume.',
            )
            return redirect('accounts:student_profile')
    else:
        form = StudentRegistrationForm()

    return render(request, 'accounts/register.html', {'form': form})


def login_view(request):
    """Role-aware login view for Students, Placement Officers, and Administrators."""
    if request.user.is_authenticated:
        return redirect('placement:dashboard_redirect')

    if request.method == 'POST':
        form = LoginForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            messages.success(request, f"Welcome back, {user.get_full_name() or user.username}!")
            next_url = request.POST.get('next') or request.GET.get('next')
            if next_url and next_url.startswith('/'):
                return redirect(next_url)
            return redirect('placement:dashboard_redirect')
        messages.error(request, 'Invalid username or password.')
    else:
        form = LoginForm()

    return render(request, 'accounts/login.html', {'form': form})


@require_POST
@login_required
def logout_view(request):
    """Secure POST logout view."""
    logout(request)
    messages.info(request, 'You have been logged out safely.')
    return redirect('placement:home')


@role_required('student')
def student_profile_view(request):
    """Unified student profile, academic details, skills, and resume management."""
    student = get_object_or_404(Student, user=request.user)
    academic = getattr(student, 'academic_detail', None)

    profile_form = StudentProfileForm(instance=student)
    academic_form = AcademicDetailForm(instance=academic)
    skill_form = SkillForm()
    resume_form = ResumeUploadForm()

    if request.method == 'POST':
        action = request.POST.get('action')

        if action == 'update_profile':
            profile_form = StudentProfileForm(request.POST, instance=student)
            if profile_form.is_valid():
                updated_student = profile_form.save()
                # Keep User full name and phone synchronized
                parts = updated_student.full_name.strip().split(' ', 1)
                request.user.first_name = parts[0]
                request.user.last_name = parts[1] if len(parts) > 1 else ''
                request.user.phone = updated_student.phone
                request.user.save(update_fields=['first_name', 'last_name', 'phone'])
                messages.success(request, 'Personal profile updated successfully.')
                return redirect('accounts:student_profile')

        elif action == 'update_academic':
            academic_form = AcademicDetailForm(request.POST, instance=academic)
            if academic_form.is_valid():
                acad_obj = academic_form.save(commit=False)
                acad_obj.student = student
                acad_obj.save()
                messages.success(request, 'Academic details saved successfully.')
                return redirect('accounts:student_profile')

        elif action == 'add_skill':
            skill_form = SkillForm(request.POST)
            if skill_form.is_valid():
                try:
                    skill_obj = skill_form.save(commit=False)
                    skill_obj.student = student
                    skill_obj.save()
                    messages.success(request, f"Skill '{skill_obj.skill_name}' added.")
                    return redirect('accounts:student_profile')
                except IntegrityError:
                    messages.warning(request, 'You have already added this skill.')

        elif action == 'upload_resume':
            resume_form = ResumeUploadForm(request.POST, request.FILES)
            if resume_form.is_valid():
                resume_obj = resume_form.save(commit=False)
                resume_obj.student = student
                resume_obj.original_filename = os.path.basename(request.FILES['file'].name)
                resume_obj.file_size = request.FILES['file'].size
                resume_obj.save()
                messages.success(request, f"Resume '{resume_obj.title}' uploaded successfully.")
                return redirect('accounts:student_profile')

    skills = student.skills.all()
    resumes = student.resumes.all()

    return render(
        request,
        'accounts/profile.html',
        {
            'student': student,
            'academic': academic,
            'profile_form': profile_form,
            'academic_form': academic_form,
            'skill_form': skill_form,
            'resume_form': resume_form,
            'skills': skills,
            'resumes': resumes,
        },
    )


@require_POST
@role_required('student')
def delete_skill_view(request, skill_id):
    student = get_object_or_404(Student, user=request.user)
    skill = get_object_or_404(Skill, pk=skill_id, student=student)
    name = skill.skill_name
    skill.delete()
    messages.info(request, f"Removed skill '{name}'.")
    return redirect('accounts:student_profile')


@require_POST
@role_required('student')
def set_primary_resume_view(request, resume_id):
    student = get_object_or_404(Student, user=request.user)
    resume = get_object_or_404(Resume, pk=resume_id, student=student)
    resume.is_primary = True
    resume.save()
    messages.success(request, f"'{resume.title}' is now your primary resume.")
    return redirect('accounts:student_profile')


@require_POST
@role_required('student')
def delete_resume_view(request, resume_id):
    student = get_object_or_404(Student, user=request.user)
    resume = get_object_or_404(Resume, pk=resume_id, student=student)
    title = resume.title
    if resume.file:
        resume.file.delete(save=False)
    resume.delete()
    messages.info(request, f"Deleted resume '{title}'.")
    return redirect('accounts:student_profile')


@login_required
def download_resume_view(request, resume_id):
    """Protected resume download: owner student, Placement Officer, or Admin only."""
    resume = get_object_or_404(Resume.objects.select_related('student__user'), pk=resume_id)
    is_owner = resume.student.user_id == request.user.id
    is_privileged = request.user.is_officer or request.user.is_admin_role
    if not (is_owner or is_privileged):
        messages.error(request, 'Unauthorized access to student resume.')
        return redirect('placement:dashboard_redirect')

    if not resume.file or not os.path.exists(resume.file.path):
        raise Http404('Resume file could not be found on server.')

    return FileResponse(
        open(resume.file.path, 'rb'),
        as_attachment=True,
        filename=resume.original_filename or os.path.basename(resume.file.name),
    )


@role_required('admin')
def manage_users_view(request):
    """Administrator view to inspect, filter, and manage Student and Officer accounts."""
    role_filter = request.GET.get('role', '').strip()
    search = request.GET.get('q', '').strip()

    users = User.objects.all().select_related('student_profile')
    if role_filter in ('student', 'officer', 'admin'):
        users = users.filter(role=role_filter)
    if search:
        users = users.filter(
            Q(username__icontains=search)
            | Q(email__icontains=search)
            | Q(first_name__icontains=search)
            | Q(last_name__icontains=search)
            | Q(student_profile__roll_number__icontains=search)
        )

    return render(
        request,
        'accounts/manage_users.html',
        {
            'users_list': users,
            'role_filter': role_filter,
            'search': search,
        },
    )


@role_required('admin')
def create_officer_view(request):
    """Administrator view to create a new Placement Officer account."""
    if request.method == 'POST':
        form = OfficerCreateForm(request.POST)
        if form.is_valid():
            officer = form.save()
            messages.success(
                request,
                f"Placement Officer account '{officer.username}' created successfully.",
            )
            return redirect('accounts:manage_users')
    else:
        form = OfficerCreateForm()

    return render(request, 'accounts/officer_create.html', {'form': form})


@require_POST
@role_required('admin')
def toggle_user_status_view(request, user_id):
    """Activate or deactivate a student/officer account."""
    target_user = get_object_or_404(User, pk=user_id)
    if target_user.pk == request.user.pk:
        messages.warning(request, 'You cannot deactivate your own active Admin account.')
        return redirect('accounts:manage_users')

    target_user.is_active = not target_user.is_active
    target_user.save(update_fields=['is_active'])
    state = 'activated' if target_user.is_active else 'deactivated'
    messages.success(request, f"Account '{target_user.username}' has been {state}.")
    return redirect('accounts:manage_users')


@require_POST
@role_required('admin')
def delete_user_view(request, user_id):
    """Delete a user account (excluding self)."""
    target_user = get_object_or_404(User, pk=user_id)
    if target_user.pk == request.user.pk:
        messages.warning(request, 'You cannot delete your own account.')
        return redirect('accounts:manage_users')

    username = target_user.username
    target_user.delete()
    messages.info(request, f"Deleted user '{username}'.")
    return redirect('accounts:manage_users')
