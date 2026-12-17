"""
Placement analytics computation and PDF / Excel report exporters.
"""
import io
from decimal import Decimal
from django.db.models import Avg, Count, Max, Q
from django.http import HttpResponse
from django.utils import timezone
import openpyxl
from openpyxl.styles import Alignment, Font, PatternFill
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from accounts.models import Student
from .models import Application, Company, JobPosting, PlacementResult


def build_placement_report_data():
    """Aggregate student-wise, company-wise, department-wise, and package analytics."""
    students_qs = Student.objects.select_related('user', 'academic_detail').prefetch_related(
        'applications__job__company',
        'applications__placement_result',
    )

    total_students = students_qs.count()
    placed_student_ids = set(
        PlacementResult.objects.filter(result_status='selected')
        .values_list('application__student_id', flat=True)
        .distinct()
    )
    total_placed_students = len(placed_student_ids)
    overall_placement_pct = (
        round((total_placed_students / total_students) * 100, 2) if total_students else 0.0
    )

    selected_results = PlacementResult.objects.filter(result_status='selected').select_related(
        'application__student',
        'application__job__company',
    )
    package_values = []
    for res in selected_results:
        pkg = res.offered_package_lpa if res.offered_package_lpa is not None else res.application.job.package_lpa
        if pkg is not None:
            package_values.append(float(pkg))

    avg_package_lpa = round(sum(package_values) / len(package_values), 2) if package_values else 0.0
    highest_package_lpa = round(max(package_values), 2) if package_values else 0.0

    # 1. Student-wise report
    student_rows = []
    for s in students_qs:
        apps = list(s.applications.all())
        selected_apps = [
            a for a in apps
            if hasattr(a, 'placement_result') and a.placement_result.result_status == 'selected'
        ]
        if selected_apps:
            best_app = max(
                selected_apps,
                key=lambda a: float(
                    a.placement_result.offered_package_lpa
                    if a.placement_result.offered_package_lpa is not None
                    else a.job.package_lpa
                ),
            )
            best_pkg = (
                best_app.placement_result.offered_package_lpa
                if best_app.placement_result.offered_package_lpa is not None
                else best_app.job.package_lpa
            )
            placement_status = 'Placed'
            placed_company = f"{best_app.job.company.name} ({best_app.job.title})"
            package_display = f"{best_pkg} LPA"
        else:
            placement_status = 'Not Placed'
            placed_company = '-'
            package_display = '-'

        academic = getattr(s, 'academic_detail', None)
        student_rows.append({
            'roll_number': s.roll_number,
            'full_name': s.full_name,
            'branch': s.get_branch_display(),
            'branch_code': s.branch,
            'cgpa': str(academic.cgpa) if academic else 'N/A',
            'backlogs': academic.active_backlogs if academic else 'N/A',
            'verified': 'Yes' if s.is_verified else 'No',
            'applications_count': len(apps),
            'placement_status': placement_status,
            'placed_company': placed_company,
            'package_display': package_display,
        })

    # 2. Company-wise report
    company_rows = []
    companies = Company.objects.prefetch_related('job_postings__applications__placement_result')
    for comp in companies:
        jobs = list(comp.job_postings.all())
        comp_apps = [app for job in jobs for app in job.applications.all()]
        shortlisted = sum(1 for a in comp_apps if a.status in ('shortlisted', 'interview_scheduled'))
        selected = [
            a for a in comp_apps
            if hasattr(a, 'placement_result') and a.placement_result.result_status == 'selected'
        ]
        rejected = [
            a for a in comp_apps
            if (hasattr(a, 'placement_result') and a.placement_result.result_status == 'rejected')
            or a.status == 'rejected'
        ]
        pkgs = [
            float(
                a.placement_result.offered_package_lpa
                if a.placement_result.offered_package_lpa is not None
                else a.job.package_lpa
            )
            for a in selected
        ]
        company_rows.append({
            'company_name': comp.name,
            'industry': comp.industry,
            'location': comp.location,
            'jobs_count': len(jobs),
            'applications_count': len(comp_apps),
            'shortlisted_count': shortlisted,
            'selected_count': len(selected),
            'rejected_count': len(rejected),
            'highest_package': round(max(pkgs), 2) if pkgs else 0.0,
            'avg_package': round(sum(pkgs) / len(pkgs), 2) if pkgs else 0.0,
        })

    # 3. Selected & Rejected students report
    results_qs = PlacementResult.objects.select_related(
        'application__student',
        'application__job__company',
    ).order_by('-declared_at')

    selection_rows = []
    for res in results_qs:
        app = res.application
        pkg = res.offered_package_lpa if res.offered_package_lpa is not None else app.job.package_lpa
        selection_rows.append({
            'roll_number': app.student.roll_number,
            'student_name': app.student.full_name,
            'branch': app.student.branch,
            'company': app.job.company.name,
            'job_title': app.job.title,
            'result_status': res.get_result_status_display(),
            'raw_status': res.result_status,
            'package_lpa': f"{pkg} LPA" if res.result_status == 'selected' else '-',
            'interview_round': res.interview_round or '-',
            'interview_date': res.interview_date.strftime('%Y-%m-%d') if res.interview_date else '-',
            'remarks': res.remarks or '-',
        })

    # 4. Department-wise statistics
    department_rows = []
    for code, label in Student.BRANCH_CHOICES:
        dept_students = [s for s in students_qs if s.branch == code]
        dept_total = len(dept_students)
        if dept_total == 0:
            continue
        dept_placed = sum(1 for s in dept_students if s.id in placed_student_ids)
        dept_pct = round((dept_placed / dept_total) * 100, 2) if dept_total else 0.0

        dept_pkgs = []
        for s in dept_students:
            for a in s.applications.all():
                if hasattr(a, 'placement_result') and a.placement_result.result_status == 'selected':
                    pkg = (
                        a.placement_result.offered_package_lpa
                        if a.placement_result.offered_package_lpa is not None
                        else a.job.package_lpa
                    )
                    if pkg is not None:
                        dept_pkgs.append(float(pkg))
        department_rows.append({
            'branch_code': code,
            'branch_name': label,
            'total_students': dept_total,
            'placed_students': dept_placed,
            'placement_percentage': dept_pct,
            'avg_package': round(sum(dept_pkgs) / len(dept_pkgs), 2) if dept_pkgs else 0.0,
            'highest_package': round(max(dept_pkgs), 2) if dept_pkgs else 0.0,
        })

    return {
        'generated_at': timezone.localtime(),
        'summary': {
            'total_students': total_students,
            'total_placed_students': total_placed_students,
            'overall_placement_pct': overall_placement_pct,
            'total_companies': Company.objects.count(),
            'total_jobs': JobPosting.objects.count(),
            'total_applications': Application.objects.count(),
            'avg_package_lpa': avg_package_lpa,
            'highest_package_lpa': highest_package_lpa,
        },
        'student_rows': student_rows,
        'company_rows': company_rows,
        'selection_rows': selection_rows,
        'department_rows': department_rows,
    }


def export_report_excel(report_data) -> HttpResponse:
    """Export multi-sheet placement analytics report as an Excel (.xlsx) workbook."""
    wb = openpyxl.Workbook()
    header_fill = PatternFill(start_color='1E3A8A', end_color='1E3A8A', fill_type='solid')
    header_font = Font(color='FFFFFF', bold=True)

    def style_header(ws, row_idx=1):
        for cell in ws[row_idx]:
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = Alignment(horizontal='center', vertical='center')

    def auto_width(ws):
        for col in ws.columns:
            max_len = max((len(str(c.value or '')) for c in col), default=10)
            ws.column_dimensions[col[0].column_letter].width = min(max_len + 4, 42)

    # Sheet 1: Summary
    ws_sum = wb.active
    ws_sum.title = 'Summary'
    ws_sum.append(['Metric', 'Value'])
    style_header(ws_sum)
    s = report_data['summary']
    summary_items = [
        ('Generated At', report_data['generated_at'].strftime('%Y-%m-%d %H:%M')),
        ('Total Registered Students', s['total_students']),
        ('Total Placed Students', s['total_placed_students']),
        ('Overall Placement Percentage', f"{s['overall_placement_pct']}%"),
        ('Total Companies', s['total_companies']),
        ('Total Job Postings', s['total_jobs']),
        ('Total Applications', s['total_applications']),
        ('Average Package (LPA)', s['avg_package_lpa']),
        ('Highest Package (LPA)', s['highest_package_lpa']),
    ]
    for k, v in summary_items:
        ws_sum.append([k, v])
    auto_width(ws_sum)

    # Sheet 2: Student-Wise Report
    ws_stu = wb.create_sheet('Student-Wise')
    ws_stu.append([
        'Roll Number', 'Full Name', 'Branch', 'CGPA', 'Backlogs',
        'Verified', 'Applications', 'Placement Status', 'Placed Company', 'Package',
    ])
    style_header(ws_stu)
    for r in report_data['student_rows']:
        ws_stu.append([
            r['roll_number'], r['full_name'], r['branch'], r['cgpa'], r['backlogs'],
            r['verified'], r['applications_count'], r['placement_status'],
            r['placed_company'], r['package_display'],
        ])
    auto_width(ws_stu)

    # Sheet 3: Company-Wise Report
    ws_comp = wb.create_sheet('Company-Wise')
    ws_comp.append([
        'Company', 'Industry', 'Location', 'Jobs Posted', 'Applications',
        'Shortlisted/Interview', 'Selected', 'Rejected', 'Avg Package (LPA)', 'Highest Package (LPA)',
    ])
    style_header(ws_comp)
    for r in report_data['company_rows']:
        ws_comp.append([
            r['company_name'], r['industry'], r['location'], r['jobs_count'],
            r['applications_count'], r['shortlisted_count'], r['selected_count'],
            r['rejected_count'], r['avg_package'], r['highest_package'],
        ])
    auto_width(ws_comp)

    # Sheet 4: Department-Wise Report
    ws_dept = wb.create_sheet('Department-Wise')
    ws_dept.append([
        'Branch Code', 'Department', 'Total Students', 'Placed Students',
        'Placement %', 'Avg Package (LPA)', 'Highest Package (LPA)',
    ])
    style_header(ws_dept)
    for r in report_data['department_rows']:
        ws_dept.append([
            r['branch_code'], r['branch_name'], r['total_students'], r['placed_students'],
            f"{r['placement_percentage']}%", r['avg_package'], r['highest_package'],
        ])
    auto_width(ws_dept)

    # Sheet 5: Selected & Rejected Report
    ws_sel = wb.create_sheet('Selected & Rejected')
    ws_sel.append([
        'Roll Number', 'Student Name', 'Branch', 'Company', 'Role',
        'Result Status', 'Offered Package', 'Interview Round', 'Interview Date', 'Remarks',
    ])
    style_header(ws_sel)
    for r in report_data['selection_rows']:
        ws_sel.append([
            r['roll_number'], r['student_name'], r['branch'], r['company'], r['job_title'],
            r['result_status'], r['package_lpa'], r['interview_round'],
            r['interview_date'], r['remarks'],
        ])
    auto_width(ws_sel)

    output = io.BytesIO()
    wb.save(output)
    output.seek(0)

    response = HttpResponse(
        output.getvalue(),
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
    )
    response['Content-Disposition'] = 'attachment; filename="placement_report.xlsx"'
    return response


def export_report_pdf(report_data) -> HttpResponse:
    """Export placement analytics summary and detailed tables as a formatted PDF."""
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=landscape(A4),
        leftMargin=0.5 * inch,
        rightMargin=0.5 * inch,
        topMargin=0.5 * inch,
        bottomMargin=0.5 * inch,
    )
    styles = getSampleStyleSheet()
    elements = []

    elements.append(Paragraph('Student Placement Management System - Official Report', styles['Title']))
    elements.append(
        Paragraph(
            f"Generated on: {report_data['generated_at'].strftime('%Y-%m-%d %H:%M')}",
            styles['Normal'],
        )
    )
    elements.append(Spacer(1, 14))

    def styled_table(data, col_widths=None):
        tbl = Table(data, colWidths=col_widths, repeatRows=1)
        tbl.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1E3A8A')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 8.5),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#CBD5E1')),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#F8FAFC')]),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('LEFTPADDING', (0, 0), (-1, -1), 6),
            ('RIGHTPADDING', (0, 0), (-1, -1), 6),
            ('TOPPADDING', (0, 0), (-1, -1), 5),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
        ]))
        return tbl

    # Summary KPIs
    s = report_data['summary']
    elements.append(Paragraph('1. Executive Summary', styles['Heading2']))
    sum_rows = [
        ['Total Students', 'Placed Students', 'Placement %', 'Companies', 'Jobs', 'Applications', 'Avg Package', 'Highest Package'],
        [
            str(s['total_students']),
            str(s['total_placed_students']),
            f"{s['overall_placement_pct']}%",
            str(s['total_companies']),
            str(s['total_jobs']),
            str(s['total_applications']),
            f"{s['avg_package_lpa']} LPA",
            f"{s['highest_package_lpa']} LPA",
        ],
    ]
    elements.append(styled_table(sum_rows))
    elements.append(Spacer(1, 14))

    # Department-wise Stats
    elements.append(Paragraph('2. Department-Wise Placement Statistics', styles['Heading2']))
    dept_rows = [['Branch', 'Department', 'Total', 'Placed', 'Placement %', 'Avg Package', 'Highest Package']]
    for r in report_data['department_rows']:
        dept_rows.append([
            r['branch_code'], r['branch_name'], str(r['total_students']),
            str(r['placed_students']), f"{r['placement_percentage']}%",
            f"{r['avg_package']} LPA", f"{r['highest_package']} LPA",
        ])
    if len(dept_rows) == 1:
        dept_rows.append(['-', 'No department data yet', '-', '-', '-', '-', '-'])
    elements.append(styled_table(dept_rows))
    elements.append(Spacer(1, 14))

    # Company-wise Stats
    elements.append(Paragraph('3. Company-Wise Placement Report', styles['Heading2']))
    comp_rows = [['Company', 'Industry', 'Jobs', 'Applications', 'Selected', 'Rejected', 'Avg LPA', 'Highest LPA']]
    for r in report_data['company_rows']:
        comp_rows.append([
            r['company_name'], r['industry'], str(r['jobs_count']),
            str(r['applications_count']), str(r['selected_count']), str(r['rejected_count']),
            f"{r['avg_package']} LPA", f"{r['highest_package']} LPA",
        ])
    if len(comp_rows) == 1:
        comp_rows.append(['-', 'No companies registered yet', '-', '-', '-', '-', '-', '-'])
    elements.append(styled_table(comp_rows))
    elements.append(Spacer(1, 14))

    # Student-wise Report
    elements.append(Paragraph('4. Student-Wise Placement Report', styles['Heading2']))
    stu_rows = [['Roll No', 'Student Name', 'Branch', 'CGPA', 'Backlogs', 'Apps', 'Status', 'Placed Company', 'Package']]
    for r in report_data['student_rows']:
        stu_rows.append([
            r['roll_number'], r['full_name'], r['branch_code'], r['cgpa'],
            str(r['backlogs']), str(r['applications_count']),
            r['placement_status'], r['placed_company'], r['package_display'],
        ])
    if len(stu_rows) == 1:
        stu_rows.append(['-', 'No students registered yet', '-', '-', '-', '-', '-', '-', '-'])
    elements.append(styled_table(stu_rows))
    elements.append(Spacer(1, 14))

    # Selected & Rejected Report
    elements.append(Paragraph('5. Selected & Rejected Candidates', styles['Heading2']))
    sel_rows = [['Roll No', 'Student', 'Branch', 'Company', 'Job Role', 'Result', 'Package', 'Round']]
    for r in report_data['selection_rows']:
        sel_rows.append([
            r['roll_number'], r['student_name'], r['branch'], r['company'],
            r['job_title'], r['result_status'], r['package_lpa'], r['interview_round'],
        ])
    if len(sel_rows) == 1:
        sel_rows.append(['-', 'No results declared yet', '-', '-', '-', '-', '-', '-'])
    elements.append(styled_table(sel_rows))

    doc.build(elements)
    pdf_bytes = buffer.getvalue()
    buffer.close()

    response = HttpResponse(pdf_bytes, content_type='application/pdf')
    response['Content-Disposition'] = 'attachment; filename="placement_report.pdf"'
    return response
