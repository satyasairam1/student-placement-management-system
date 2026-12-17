from django.urls import path
from . import views

app_name = 'placement'

urlpatterns = [
    path('', views.home_view, name='home'),
    path('about/', views.about_view, name='about'),
    path('dashboard/', views.dashboard_redirect_view, name='dashboard_redirect'),
    path('dashboard/student/', views.student_dashboard_view, name='student_dashboard'),
    path('dashboard/officer/', views.officer_dashboard_view, name='officer_dashboard'),
    path('dashboard/admin/', views.admin_dashboard_view, name='admin_dashboard'),

    # Companies
    path('companies/', views.company_list_view, name='company_list'),
    path('companies/add/', views.company_create_view, name='company_create'),
    path('companies/<int:company_id>/edit/', views.company_edit_view, name='company_edit'),
    path('companies/<int:company_id>/delete/', views.company_delete_view, name='company_delete'),

    # Jobs & Eligibility
    path('jobs/', views.job_list_view, name='job_list'),
    path('jobs/add/', views.job_create_view, name='job_create'),
    path('jobs/<int:job_id>/', views.job_detail_view, name='job_detail'),
    path('jobs/<int:job_id>/edit/', views.job_edit_view, name='job_edit'),
    path('jobs/<int:job_id>/delete/', views.job_delete_view, name='job_delete'),
    path('jobs/<int:job_id>/applicants/', views.job_applicants_view, name='job_applicants'),
    path('jobs/<int:job_id>/apply/', views.apply_job_view, name='apply_job'),

    # Applications & Results
    path('applications/', views.application_list_view, name='application_list'),
    path('applications/<int:application_id>/update/', views.application_update_view, name='application_update'),

    # Students & Verification
    path('students/', views.student_list_view, name='student_list'),
    path('students/<int:student_id>/', views.student_detail_view, name='student_detail'),

    # Reports & Exports
    path('reports/', views.reports_view, name='reports'),
    path('reports/export/pdf/', views.export_reports_pdf_view, name='export_reports_pdf'),
    path('reports/export/excel/', views.export_reports_excel_view, name='export_reports_excel'),
]
