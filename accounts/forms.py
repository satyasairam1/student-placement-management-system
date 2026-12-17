"""Forms for registration, authentication, student profile, academics, skills, and resumes."""
from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.db import transaction
from .models import AcademicDetail, Resume, Skill, Student, User


class StyledFormMixin:
    """Apply consistent Bootstrap 5 classes to all form fields."""

    def _apply_bootstrap_classes(self):
        for field in self.fields.values():
            widget = field.widget
            if isinstance(widget, forms.CheckboxInput):
                widget.attrs.setdefault('class', 'form-check-input')
            elif isinstance(widget, forms.Select):
                widget.attrs.setdefault('class', 'form-select')
            elif isinstance(widget, forms.CheckboxSelectMultiple):
                widget.attrs.setdefault('class', 'form-check-input')
            else:
                widget.attrs.setdefault('class', 'form-control')


class LoginForm(StyledFormMixin, AuthenticationForm):
    username = forms.CharField(
        widget=forms.TextInput(attrs={'placeholder': 'Enter username', 'autofocus': True})
    )
    password = forms.CharField(
        widget=forms.PasswordInput(attrs={'placeholder': 'Enter password'})
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._apply_bootstrap_classes()


class StudentRegistrationForm(StyledFormMixin, UserCreationForm):
    """Registration form strictly for Students (creates User + Student profile atomically)."""

    full_name = forms.CharField(max_length=120)
    roll_number = forms.CharField(max_length=30)
    email = forms.EmailField()
    phone = forms.CharField(max_length=15, required=False)
    branch = forms.ChoiceField(choices=Student.BRANCH_CHOICES)
    batch_year = forms.IntegerField(min_value=2000, max_value=2100, initial=2026)

    class Meta:
        model = User
        fields = ('username', 'email', 'phone', 'password1', 'password2')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._apply_bootstrap_classes()

    def clean_roll_number(self):
        roll = self.cleaned_data['roll_number'].strip().upper()
        if Student.objects.filter(roll_number__iexact=roll).exists():
            raise forms.ValidationError('A student with this roll number is already registered.')
        return roll

    def clean_email(self):
        email = self.cleaned_data['email'].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError('An account with this email already exists.')
        return email

    @transaction.atomic
    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data['email']
        user.phone = self.cleaned_data.get('phone', '')
        user.role = User.Role.STUDENT
        name_parts = self.cleaned_data['full_name'].strip().split(' ', 1)
        user.first_name = name_parts[0]
        user.last_name = name_parts[1] if len(name_parts) > 1 else ''
        if commit:
            user.save()
            Student.objects.create(
                user=user,
                roll_number=self.cleaned_data['roll_number'],
                full_name=self.cleaned_data['full_name'].strip(),
                branch=self.cleaned_data['branch'],
                batch_year=self.cleaned_data['batch_year'],
                phone=self.cleaned_data.get('phone', ''),
            )
        return user


class OfficerCreateForm(StyledFormMixin, UserCreationForm):
    """Form used by Administrators to create Placement Officer accounts."""

    first_name = forms.CharField(max_length=80)
    last_name = forms.CharField(max_length=80, required=False)
    email = forms.EmailField()
    phone = forms.CharField(max_length=15, required=False)

    class Meta:
        model = User
        fields = ('username', 'first_name', 'last_name', 'email', 'phone', 'password1', 'password2')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._apply_bootstrap_classes()

    def clean_email(self):
        email = self.cleaned_data['email'].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError('An account with this email already exists.')
        return email

    def save(self, commit=True):
        user = super().save(commit=False)
        user.role = User.Role.OFFICER
        user.is_staff = False
        if commit:
            user.save()
        return user


class StudentProfileForm(StyledFormMixin, forms.ModelForm):
    """Personal profile update form for Students."""

    date_of_birth = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={'type': 'date'}),
    )

    class Meta:
        model = Student
        fields = (
            'full_name',
            'branch',
            'batch_year',
            'gender',
            'date_of_birth',
            'phone',
            'address',
            'linkedin_url',
            'github_url',
        )
        widgets = {
            'address': forms.Textarea(attrs={'rows': 3}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._apply_bootstrap_classes()


class AcademicDetailForm(StyledFormMixin, forms.ModelForm):
    """Academic performance form for Students including B.Tech CGPA and Percentage."""

    class Meta:
        model = AcademicDetail
        fields = (
            'tenth_percentage',
            'twelfth_percentage',
            'diploma_percentage',
            'btech_qualification',
            'cgpa',
            'btech_percentage',
            'active_backlogs',
            'backlog_history',
            'graduation_year',
            'college_name',
            'university',
        )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._apply_bootstrap_classes()
        self.fields['btech_qualification'].widget.attrs['placeholder'] = 'e.g., B.Tech in Computer Science & Engineering'
        self.fields['cgpa'].widget.attrs['placeholder'] = 'e.g., 8.50'
        self.fields['btech_percentage'].widget.attrs['placeholder'] = 'e.g., 80.75'


class SkillForm(StyledFormMixin, forms.ModelForm):
    """Add technical or communication skill for a Student."""

    class Meta:
        model = Skill
        fields = ('skill_name', 'category', 'proficiency')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._apply_bootstrap_classes()
        self.fields['skill_name'].widget.attrs['placeholder'] = 'e.g., Python, SQL, Public Speaking'


class ResumeUploadForm(StyledFormMixin, forms.ModelForm):
    """Upload PDF or DOCX resume."""

    class Meta:
        model = Resume
        fields = ('title', 'file', 'is_primary')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._apply_bootstrap_classes()
        self.fields['title'].widget.attrs['placeholder'] = 'e.g., Software Developer Resume 2026'
        self.fields['file'].widget.attrs['accept'] = '.pdf,.docx'
