"""Seed realistic sample data for Student Placement Management System."""
from datetime import timedelta
from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone
from accounts.models import AcademicDetail, Resume, Skill, Student, User
from placement.models import Application, Company, JobEligibility, JobPosting, PlacementResult


class Command(BaseCommand):
    help = 'Populate the database with sample users, companies, jobs, applications, and results.'

    @transaction.atomic
    def handle(self, *args, **options):
        # 1. Admin & Placement Officer
        admin_user, created = User.objects.get_or_create(
            username='admin',
            defaults={
                'email': 'admin@campusplace.edu',
                'first_name': 'System',
                'last_name': 'Administrator',
                'role': User.Role.ADMIN,
                'is_staff': True,
                'is_superuser': True,
            },
        )
        if created:
            admin_user.set_password('Admin@123')
            admin_user.save()

        officer_user, created = User.objects.get_or_create(
            username='officer1',
            defaults={
                'email': 'officer@campusplace.edu',
                'first_name': 'Priya',
                'last_name': 'Sharma',
                'role': User.Role.OFFICER,
                'phone': '9876543210',
            },
        )
        if created:
            officer_user.set_password('Officer@123')
            officer_user.save()

        # 2. Sample Students
        sample_students = [
            ('student1', '22CSE001', 'Aarav Patel', 'CSE', '8.65', 0, '88.5', '86.0', True),
            ('student2', '22IT002', 'Sneha Verma', 'IT', '7.45', 0, '82.0', '80.5', True),
            ('student3', '22CSE003', 'Rohan Mehta', 'CSE', '6.40', 1, '74.0', '71.0', False),
            ('student4', '22ECE004', 'Ananya Rao', 'ECE', '8.10', 0, '90.0', '87.5', True),
        ]

        student_objs = []
        sample_pdf_bytes = b'%PDF-1.4\n1 0 obj\n<< /Type /Catalog >>\nendobj\ntrailer\n<< /Root 1 0 R >>\n%%EOF\n'

        for uname, roll, name, branch, cgpa, backlogs, tenth, twelfth, verified in sample_students:
            u, u_created = User.objects.get_or_create(
                username=uname,
                defaults={
                    'email': f'{uname}@campusplace.edu',
                    'first_name': name.split()[0],
                    'last_name': name.split()[-1],
                    'role': User.Role.STUDENT,
                },
            )
            if u_created:
                u.set_password('Student@123')
                u.save()

            stu, _ = Student.objects.get_or_create(
                user=u,
                defaults={
                    'roll_number': roll,
                    'full_name': name,
                    'branch': branch,
                    'batch_year': 2026,
                    'phone': '9000000000',
                    'is_verified': verified,
                    'verified_by': officer_user if verified else None,
                    'verified_at': timezone.now() if verified else None,
                },
            )
            btech_pct = round((float(cgpa) - 0.5) * 10, 2)
            acad, _ = AcademicDetail.objects.get_or_create(
                student=stu,
                defaults={
                    'tenth_percentage': tenth,
                    'twelfth_percentage': twelfth,
                    'btech_qualification': f'B.Tech in {stu.get_branch_display()}',
                    'cgpa': cgpa,
                    'btech_percentage': f'{btech_pct:.2f}',
                    'active_backlogs': backlogs,
                    'graduation_year': 2026,
                },
            )
            if acad.btech_percentage is None:
                acad.btech_qualification = f'B.Tech in {stu.get_branch_display()}'
                acad.btech_percentage = f'{btech_pct:.2f}'
                acad.save(update_fields=['btech_qualification', 'btech_percentage'])
            Skill.objects.get_or_create(student=stu, skill_name='Python', defaults={'category': 'technical', 'proficiency': 'advanced'})
            Skill.objects.get_or_create(student=stu, skill_name='Communication', defaults={'category': 'communication', 'proficiency': 'advanced'})

            if not stu.resumes.exists():
                res = Resume(
                    student=stu,
                    title=f'{name} Resume',
                    original_filename=f'{roll}_resume.pdf',
                    is_primary=True,
                )
                res.file.save(f'{roll}_resume.pdf', ContentFile(sample_pdf_bytes), save=True)

            student_objs.append(stu)

        # 3. Companies & Job Postings
        comp1, _ = Company.objects.get_or_create(
            name='TechNova Solutions',
            defaults={
                'industry': 'Software & Cloud',
                'location': 'Bengaluru',
                'website': 'https://technova.example.com',
                'hr_name': 'Vikram Nair',
                'hr_email': 'careers@technova.example.com',
                'created_by': officer_user,
            },
        )
        comp2, _ = Company.objects.get_or_create(
            name='FinCore Analytics',
            defaults={
                'industry': 'FinTech',
                'location': 'Hyderabad',
                'website': 'https://fincore.example.com',
                'hr_name': 'Meera Iyer',
                'hr_email': 'hr@fincore.example.com',
                'created_by': officer_user,
            },
        )

        deadline = timezone.localdate() + timedelta(days=30)
        job1, _ = JobPosting.objects.get_or_create(
            company=comp1,
            title='Software Development Engineer',
            defaults={
                'job_type': 'Full-Time',
                'location': 'Bengaluru',
                'package_lpa': '12.50',
                'vacancies': 8,
                'application_deadline': deadline,
                'description': 'Build scalable backend microservices and web applications using Python/Django and cloud-native tools.',
                'posted_by': officer_user,
            },
        )
        JobEligibility.objects.get_or_create(
            job=job1,
            defaults={
                'min_cgpa': '7.00',
                'max_backlogs': 0,
                'min_tenth_percentage': '70.00',
                'min_twelfth_percentage': '70.00',
                'allowed_branches': 'CSE,IT',
                'required_skills': 'Python, Django, SQL',
            },
        )

        job2, _ = JobPosting.objects.get_or_create(
            company=comp2,
            title='Associate Data Analyst',
            defaults={
                'job_type': 'Full-Time',
                'location': 'Hyderabad',
                'package_lpa': '9.00',
                'vacancies': 5,
                'application_deadline': deadline,
                'description': 'Analyze financial datasets, build dashboards, and automate reporting pipelines.',
                'posted_by': officer_user,
            },
        )
        JobEligibility.objects.get_or_create(
            job=job2,
            defaults={
                'min_cgpa': '7.50',
                'max_backlogs': 0,
                'min_tenth_percentage': '75.00',
                'min_twelfth_percentage': '75.00',
                'allowed_branches': 'CSE,IT,ECE',
                'required_skills': 'SQL, Python, Excel',
            },
        )

        # 4. Applications & Sample Result
        app1, _ = Application.objects.get_or_create(
            student=student_objs[0],
            job=job1,
            defaults={
                'resume': student_objs[0].primary_resume,
                'status': 'selected',
                'eligibility_summary': 'All eligibility criteria satisfied.',
            },
        )
        PlacementResult.objects.get_or_create(
            application=app1,
            defaults={
                'result_status': 'selected',
                'offered_package_lpa': '12.50',
                'interview_round': 'Final HR + Technical Round',
                'interview_date': timezone.localdate(),
                'remarks': 'Strong problem solving and Django project experience.',
                'updated_by': officer_user,
            },
        )

        Application.objects.get_or_create(
            student=student_objs[1],
            job=job1,
            defaults={
                'resume': student_objs[1].primary_resume,
                'status': 'shortlisted',
                'eligibility_summary': 'All eligibility criteria satisfied.',
            },
        )

        self.stdout.write(self.style.SUCCESS('Sample placement data seeded successfully!'))
        self.stdout.write('Demo accounts:')
        self.stdout.write('  Admin   : admin / Admin@123')
        self.stdout.write('  Officer : officer1 / Officer@123')
        self.stdout.write('  Student : student1 / Student@123 (Eligible & Selected)')
        self.stdout.write('  Student : student3 / Student@123 (Ineligible example)')
