"""Forms for Company, JobPosting, JobEligibility, Application, and PlacementResult."""
from django import forms
from accounts.forms import StyledFormMixin
from accounts.models import Resume, Student
from .models import Application, Company, JobEligibility, JobPosting, PlacementResult


class CompanyForm(StyledFormMixin, forms.ModelForm):
    class Meta:
        model = Company
        fields = (
            'name',
            'industry',
            'location',
            'website',
            'hr_name',
            'hr_email',
            'hr_phone',
            'description',
            'is_active',
        )
        widgets = {
            'description': forms.Textarea(attrs={'rows': 3}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._apply_bootstrap_classes()


class JobPostingForm(StyledFormMixin, forms.ModelForm):
    application_deadline = forms.DateField(
        widget=forms.DateInput(attrs={'type': 'date'}),
    )

    class Meta:
        model = JobPosting
        fields = (
            'company',
            'title',
            'job_type',
            'location',
            'package_lpa',
            'vacancies',
            'application_deadline',
            'status',
            'description',
        )
        widgets = {
            'description': forms.Textarea(attrs={'rows': 4}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['company'].queryset = Company.objects.filter(is_active=True)
        self._apply_bootstrap_classes()


class JobEligibilityForm(StyledFormMixin, forms.ModelForm):
    branches = forms.MultipleChoiceField(
        choices=Student.BRANCH_CHOICES,
        required=False,
        widget=forms.CheckboxSelectMultiple,
        help_text='Leave all unchecked to allow every branch.',
    )

    class Meta:
        model = JobEligibility
        fields = (
            'min_cgpa',
            'max_backlogs',
            'min_tenth_percentage',
            'min_twelfth_percentage',
            'allowed_batch_years',
            'required_skills',
            'require_verified_profile',
        )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance and self.instance.pk and self.instance.allowed_branches:
            self.initial['branches'] = self.instance.allowed_branches_list
        self._apply_bootstrap_classes()
        self.fields['allowed_batch_years'].widget.attrs['placeholder'] = 'e.g., 2026, 2027 (blank = all)'
        self.fields['required_skills'].widget.attrs['placeholder'] = 'e.g., Python, Django, SQL'

    def save(self, commit=True):
        instance = super().save(commit=False)
        selected_branches = self.cleaned_data.get('branches', [])
        instance.allowed_branches = ','.join(selected_branches)
        if commit:
            instance.save()
        return instance


class ApplicationApplyForm(StyledFormMixin, forms.ModelForm):
    class Meta:
        model = Application
        fields = ('resume', 'cover_note')
        widgets = {
            'cover_note': forms.Textarea(
                attrs={
                    'rows': 3,
                    'placeholder': 'Optional brief note highlighting relevant projects or skills...',
                }
            ),
        }

    def __init__(self, *args, student=None, **kwargs):
        super().__init__(*args, **kwargs)
        if student is not None:
            self.fields['resume'].queryset = Resume.objects.filter(student=student)
            primary = student.primary_resume
            if primary:
                self.fields['resume'].initial = primary.pk
        self.fields['resume'].required = True
        self.fields['resume'].empty_label = '-- Select a Resume --'
        self._apply_bootstrap_classes()


class ApplicationResultUpdateForm(StyledFormMixin, forms.Form):
    """Combined form for updating Application status and PlacementResult."""

    application_status = forms.ChoiceField(choices=Application.STATUS_CHOICES)
    result_status = forms.ChoiceField(
        choices=[('', '-- No Final Result Declared Yet --')] + list(PlacementResult.RESULT_CHOICES),
        required=False,
    )
    offered_package_lpa = forms.DecimalField(
        max_digits=6,
        decimal_places=2,
        min_value=0,
        required=False,
    )
    interview_round = forms.CharField(max_length=100, required=False)
    interview_date = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={'type': 'date'}),
    )
    remarks = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={'rows': 3}),
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._apply_bootstrap_classes()


class StudentVerificationForm(StyledFormMixin, forms.ModelForm):
    class Meta:
        model = Student
        fields = ('is_verified', 'verification_notes')
        widgets = {
            'verification_notes': forms.Textarea(attrs={'rows': 2, 'placeholder': 'Optional verification remarks...'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._apply_bootstrap_classes()
