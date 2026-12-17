"""
Automatic Eligibility Checking Engine.

Compares a student's branch, batch year, verification status, and academic
records (CGPA, 10th %, 12th/Diploma %, active backlogs) against a job posting's
JobEligibility criteria.
"""
from dataclasses import dataclass, field
from decimal import Decimal


def _to_decimal(val, default='0'):
    if val is None or val == '':
        return Decimal(default)
    return Decimal(str(val))


@dataclass
class EligibilityResult:
    is_eligible: bool
    reasons: list = field(default_factory=list)
    checks: list = field(default_factory=list)

    @property
    def status_label(self):
        return 'Eligible' if self.is_eligible else 'Not Eligible'

    @property
    def summary_text(self):
        if self.is_eligible:
            return 'All eligibility criteria satisfied.'
        return ' | '.join(self.reasons)


def evaluate_eligibility(student, job) -> EligibilityResult:
    """Evaluate whether `student` satisfies all criteria for `job`."""
    criteria = getattr(job, 'eligibility', None)
    checks = []
    reasons = []

    if criteria is None:
        return EligibilityResult(
            is_eligible=True,
            reasons=[],
            checks=[{
                'label': 'General Criteria',
                'required': 'Open to all students',
                'actual': 'No restrictions configured',
                'passed': True,
            }],
        )

    # 1. Branch Check
    allowed_branches = criteria.allowed_branches_list
    if allowed_branches:
        branch_passed = student.branch.upper() in allowed_branches
        allowed_display = ', '.join(criteria.allowed_branch_labels)
        checks.append({
            'label': 'Branch / Department',
            'required': allowed_display,
            'actual': student.get_branch_display(),
            'passed': branch_passed,
        })
        if not branch_passed:
            reasons.append(
                f"Branch '{student.get_branch_display()}' is not eligible "
                f"(Required: {allowed_display})."
            )
    else:
        checks.append({
            'label': 'Branch / Department',
            'required': 'All Branches',
            'actual': student.get_branch_display(),
            'passed': True,
        })

    # 2. Batch Year Check
    allowed_batches = criteria.allowed_batch_years_list
    if allowed_batches:
        batch_passed = str(student.batch_year) in allowed_batches
        checks.append({
            'label': 'Batch Year',
            'required': ', '.join(allowed_batches),
            'actual': str(student.batch_year),
            'passed': batch_passed,
        })
        if not batch_passed:
            reasons.append(
                f"Batch year {student.batch_year} does not match allowed batches "
                f"({', '.join(allowed_batches)})."
            )

    # 3. Profile Verification Check (if enabled by officer)
    if criteria.require_verified_profile:
        verified_passed = bool(student.is_verified)
        checks.append({
            'label': 'Officer Profile Verification',
            'required': 'Verified Profile',
            'actual': 'Verified' if verified_passed else 'Pending Verification',
            'passed': verified_passed,
        })
        if not verified_passed:
            reasons.append('Your profile must be verified by a Placement Officer first.')

    # 4. Academic Details Presence & Threshold Checks
    academic = getattr(student, 'academic_detail', None)
    if academic is None:
        checks.append({
            'label': 'Academic Details',
            'required': f"CGPA >= {criteria.min_cgpa}, Max Backlogs <= {criteria.max_backlogs}",
            'actual': 'Not Submitted',
            'passed': False,
        })
        reasons.append('Academic details are missing. Please update your academic profile.')
        return EligibilityResult(is_eligible=False, reasons=reasons, checks=checks)

    # 4a. CGPA Check
    actual_cgpa = _to_decimal(academic.cgpa)
    req_cgpa = _to_decimal(criteria.min_cgpa)
    cgpa_passed = actual_cgpa >= req_cgpa
    checks.append({
        'label': 'Minimum CGPA',
        'required': f">= {req_cgpa}",
        'actual': str(actual_cgpa),
        'passed': cgpa_passed,
    })
    if not cgpa_passed:
        reasons.append(
            f"CGPA {actual_cgpa} is below the minimum required CGPA of {req_cgpa}."
        )

    # 4b. Active Backlogs Check
    actual_backlogs = int(academic.active_backlogs or 0)
    max_backlogs = int(criteria.max_backlogs or 0)
    backlog_passed = actual_backlogs <= max_backlogs
    checks.append({
        'label': 'Maximum Active Backlogs',
        'required': f"<= {max_backlogs}",
        'actual': str(actual_backlogs),
        'passed': backlog_passed,
    })
    if not backlog_passed:
        reasons.append(
            f"Active backlogs ({actual_backlogs}) exceed maximum allowed "
            f"({max_backlogs})."
        )

    # 4c. 10th Percentage Check
    actual_tenth = _to_decimal(academic.tenth_percentage)
    req_tenth = _to_decimal(criteria.min_tenth_percentage)
    tenth_passed = actual_tenth >= req_tenth
    checks.append({
        'label': '10th Percentage',
        'required': f">= {req_tenth}%",
        'actual': f"{actual_tenth}%",
        'passed': tenth_passed,
    })
    if not tenth_passed:
        reasons.append(
            f"10th percentage ({actual_tenth}%) is below minimum "
            f"required ({req_tenth}%)."
        )

    # 4d. 12th / Diploma Percentage Check
    qualifying_higher_sec = max(
        _to_decimal(academic.twelfth_percentage),
        _to_decimal(academic.diploma_percentage),
    )
    req_twelfth = _to_decimal(criteria.min_twelfth_percentage)
    twelfth_passed = qualifying_higher_sec >= req_twelfth
    checks.append({
        'label': '12th / Diploma Percentage',
        'required': f">= {req_twelfth}%",
        'actual': f"{qualifying_higher_sec}%",
        'passed': twelfth_passed,
    })
    if not twelfth_passed:
        reasons.append(
            f"12th/Diploma percentage ({qualifying_higher_sec}%) is below minimum "
            f"required ({req_twelfth}%)."
        )

    return EligibilityResult(
        is_eligible=(len(reasons) == 0),
        reasons=reasons,
        checks=checks,
    )
