"""Comprehensive automated test suite for Student Placement Management System."""
import shutil
import tempfile
from datetime import timedelta
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from accounts.models import AcademicDetail, Resume, Skill, Student, User, validate_resume_file
from placement.eligibility import evaluate_eligibility
from placement.models import Application, Company, JobEligibility, JobPosting, PlacementResult


TEMP_MEDIA_ROOT = tempfile.mkdtemp()


@override_settings(MEDIA_ROOT=TEMP_MEDIA_ROOT)
class PlacementSystemTestSuite(TestCase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(TEMP_MEDIA_ROOT, ignore_errors=True)

    def setUp(self):
        self.admin = User.objects.create_superuser(
            username='admin_test',
            email='admin@test.edu',
            password='StrongPassword123!',
        )
        self.officer = User.objects.create_user(
            username='officer_test',
            email='officer@test.edu',
            password='StrongPassword123!',
            role=User.Role.OFFICER,
        )
        self.student_user = User.objects.create_user(
            username='student_ok',
            email='student_ok@test.edu',
            password='StrongPassword123!',
            role=User.Role.STUDENT,
        )
        self.student = Student.objects.create(
            user=self.student_user,
            roll_number='22CSE101',
            full_name='Alice Developer',
            branch='CSE',
            batch_year=2026,
            is_verified=True,
        )
        AcademicDetail.objects.create(
            student=self.student,
            tenth_percentage='85.00',
            twelfth_percentage='84.00',
            cgpa='8.20',
            active_backlogs=0,
            graduation_year=2026,
        )
        self.resume_file = SimpleUploadedFile(
            'alice_resume.pdf',
            b'%PDF-1.4\n1 0 obj\n<<>>\nendobj\ntrailer\n<<>>\n%%EOF\n',
            content_type='application/pdf',
        )
        self.resume = Resume.objects.create(
            student=self.student,
            title='Alice Primary Resume',
            file=self.resume_file,
            original_filename='alice_resume.pdf',
            is_primary=True,
        )

        self.ineligible_user = User.objects.create_user(
            username='student_low',
            email='student_low@test.edu',
            password='StrongPassword123!',
            role=User.Role.STUDENT,
        )
        self.ineligible_student = Student.objects.create(
            user=self.ineligible_user,
            roll_number='22ME102',
            full_name='Bob Mechanical',
            branch='ME',
            batch_year=2026,
        )
        AcademicDetail.objects.create(
            student=self.ineligible_student,
            tenth_percentage='68.00',
            twelfth_percentage='65.00',
            cgpa='6.20',
            active_backlogs=2,
            graduation_year=2026,
        )

        self.company = Company.objects.create(
            name='Acme Software',
            industry='IT Services',
            location='Pune',
            hr_name='HR Lead',
            hr_email='hr@acme.test',
            created_by=self.officer,
        )
        self.job = JobPosting.objects.create(
            company=self.company,
            title='Backend Engineer',
            job_type='Full-Time',
            location='Pune',
            package_lpa='10.00',
            vacancies=4,
            application_deadline=timezone.localdate() + timedelta(days=10),
            description='Develop Django APIs.',
            posted_by=self.officer,
        )
        self.criteria = JobEligibility.objects.create(
            job=self.job,
            min_cgpa='7.00',
            max_backlogs=0,
            min_tenth_percentage='60.00',
            min_twelfth_percentage='60.00',
            allowed_branches='CSE,IT',
        )

    def test_automatic_eligibility_engine(self):
        ok_res = evaluate_eligibility(self.student, self.job)
        self.assertTrue(ok_res.is_eligible)
        self.assertEqual(ok_res.reasons, [])

        bad_res = evaluate_eligibility(self.ineligible_student, self.job)
        self.assertFalse(bad_res.is_eligible)
        joined = ' '.join(bad_res.reasons)
        self.assertIn('Branch', joined)
        self.assertIn('CGPA', joined)
        self.assertIn('Active backlogs', joined)

    def test_role_based_access_control(self):
        self.client.login(username='student_ok', password='StrongPassword123!')
        resp = self.client.get(reverse('placement:company_create'))
        self.assertRedirects(resp, reverse('placement:dashboard_redirect'), fetch_redirect_response=False)

        resp_admin = self.client.get(reverse('accounts:manage_users'))
        self.assertRedirects(resp_admin, reverse('placement:dashboard_redirect'), fetch_redirect_response=False)

        self.client.login(username='officer_test', password='StrongPassword123!')
        resp_officer = self.client.get(reverse('placement:company_list'))
        self.assertEqual(resp_officer.status_code, 200)
        resp_officer_admin = self.client.get(reverse('accounts:manage_users'))
        self.assertRedirects(resp_officer_admin, reverse('placement:dashboard_redirect'), fetch_redirect_response=False)

    def test_resume_file_validation_rejects_fake_pdf(self):
        fake_pdf = SimpleUploadedFile('malware.exe.pdf', b'MZ\x90\x00notapdf', content_type='application/pdf')
        with self.assertRaises(ValidationError):
            validate_resume_file(fake_pdf)

    def test_eligible_student_can_apply_and_ineligible_blocked(self):
        # Ineligible student blocked
        self.client.login(username='student_low', password='StrongPassword123!')
        resp_bad = self.client.post(
            reverse('placement:apply_job', args=[self.job.id]),
            {'resume': self.resume.id},
        )
        self.assertEqual(resp_bad.status_code, 302)
        self.assertFalse(Application.objects.filter(student=self.ineligible_student, job=self.job).exists())

        # Eligible student succeeds
        self.client.login(username='student_ok', password='StrongPassword123!')
        resp_ok = self.client.post(
            reverse('placement:apply_job', args=[self.job.id]),
            {'resume': self.resume.id, 'cover_note': 'Excited to apply.'},
        )
        self.assertRedirects(resp_ok, reverse('placement:application_list'))
        app = Application.objects.get(student=self.student, job=self.job)
        self.assertEqual(app.status, 'applied')

    def test_officer_updates_result_and_exports_reports(self):
        app = Application.objects.create(student=self.student, job=self.job, resume=self.resume)
        self.client.login(username='officer_test', password='StrongPassword123!')
        resp = self.client.post(
            reverse('placement:application_update', args=[app.id]),
            {
                'application_status': 'interview_scheduled',
                'result_status': 'selected',
                'offered_package_lpa': '11.50',
                'interview_round': 'Final Round',
                'remarks': 'Hired!',
            },
        )
        self.assertRedirects(resp, reverse('placement:application_list'))
        app.refresh_from_db()
        self.assertEqual(app.status, 'selected')
        self.assertEqual(app.placement_result.result_status, 'selected')

        # Test Reports Page + PDF & Excel Exports
        self.assertEqual(self.client.get(reverse('placement:reports')).status_code, 200)

        pdf_resp = self.client.get(reverse('placement:export_reports_pdf'))
        self.assertEqual(pdf_resp.status_code, 200)
        self.assertEqual(pdf_resp['Content-Type'], 'application/pdf')
        self.assertTrue(pdf_resp.content.startswith(b'%PDF-'))

        xlsx_resp = self.client.get(reverse('placement:export_reports_excel'))
        self.assertEqual(xlsx_resp.status_code, 200)
        self.assertIn('spreadsheetml', xlsx_resp['Content-Type'])
        self.assertTrue(xlsx_resp.content.startswith(b'PK'))

    def test_dashboards_and_public_pages_render(self):
        self.assertEqual(self.client.get(reverse('placement:home')).status_code, 200)
        self.assertEqual(self.client.get(reverse('placement:about')).status_code, 200)

        self.client.login(username='student_ok', password='StrongPassword123!')
        self.assertEqual(self.client.get(reverse('placement:student_dashboard')).status_code, 200)
        self.assertEqual(self.client.get(reverse('accounts:student_profile')).status_code, 200)

        self.client.login(username='officer_test', password='StrongPassword123!')
        self.assertEqual(self.client.get(reverse('placement:officer_dashboard')).status_code, 200)
        self.assertEqual(self.client.get(reverse('placement:job_applicants', args=[self.job.id])).status_code, 200)

        self.client.login(username='admin_test', password='StrongPassword123!')
        self.assertEqual(self.client.get(reverse('placement:admin_dashboard')).status_code, 200)
        self.assertEqual(self.client.get(reverse('accounts:manage_users')).status_code, 200)

    def test_student_registration_and_resume_download_protection(self):
        resp = self.client.post(
            reverse('accounts:register'),
            {
                'full_name': 'New Student',
                'roll_number': '22IT999',
                'username': 'newstudent999',
                'email': 'new999@test.edu',
                'branch': 'IT',
                'batch_year': 2026,
                'phone': '9123456789',
                'password1': 'ComplexPass#2026',
                'password2': 'ComplexPass#2026',
            },
        )
        self.assertRedirects(resp, reverse('accounts:student_profile'))
        self.assertTrue(Student.objects.filter(roll_number='22IT999').exists())

        # Unrelated student cannot download Alice's resume
        resp_dl = self.client.get(reverse('accounts:download_resume', args=[self.resume.id]))
        self.assertRedirects(resp_dl, reverse('placement:dashboard_redirect'), fetch_redirect_response=False)

    def test_update_btech_qualification_cgpa_and_percentage(self):
        self.client.login(username='student_ok', password='StrongPassword123!')
        resp = self.client.post(
            reverse('accounts:student_profile'),
            {
                'action': 'update_academic',
                'tenth_percentage': '86.00',
                'twelfth_percentage': '85.00',
                'diploma_percentage': '',
                'btech_qualification': 'B.Tech in Computer Science & Engineering',
                'cgpa': '8.75',
                'btech_percentage': '82.50',
                'active_backlogs': '0',
                'backlog_history': '0',
                'graduation_year': '2026',
                'college_name': 'Institute of Engineering & Technology',
                'university': 'JNTU',
            },
        )
        self.assertRedirects(resp, reverse('accounts:student_profile'))
        self.student.academic_detail.refresh_from_db()
        self.assertEqual(self.student.academic_detail.btech_qualification, 'B.Tech in Computer Science & Engineering')
        self.assertEqual(str(self.student.academic_detail.cgpa), '8.75')
        self.assertEqual(str(self.student.academic_detail.btech_percentage), '82.50')
