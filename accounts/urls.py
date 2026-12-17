from django.urls import path
from . import views

app_name = 'accounts'

urlpatterns = [
    path('register/', views.register_view, name='register'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('profile/', views.student_profile_view, name='student_profile'),
    path('skills/<int:skill_id>/delete/', views.delete_skill_view, name='delete_skill'),
    path('resumes/<int:resume_id>/primary/', views.set_primary_resume_view, name='set_primary_resume'),
    path('resumes/<int:resume_id>/delete/', views.delete_resume_view, name='delete_resume'),
    path('resumes/<int:resume_id>/download/', views.download_resume_view, name='download_resume'),
    path('users/', views.manage_users_view, name='manage_users'),
    path('users/create-officer/', views.create_officer_view, name='create_officer'),
    path('users/<int:user_id>/toggle/', views.toggle_user_status_view, name='toggle_user_status'),
    path('users/<int:user_id>/delete/', views.delete_user_view, name='delete_user'),
]
