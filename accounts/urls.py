from django.urls import path
from django.views.generic import RedirectView

from . import views

urlpatterns = [
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('register/', views.register_owner, name='register_owner'),
    path('register/doctor/', views.register_doctor, name='register_doctor'),
    path('pending-approval/', views.pending_approval, name='pending_approval'),
    path('dashboard/', views.dashboard_redirect, name='dashboard'),
    path('dashboard/owner/', views.owner_dashboard, name='owner_dashboard'),
    path('dashboard/owner/profile/', views.edit_owner_profile, name='edit_owner_profile'),
    path('dashboard/doctor/', views.doctor_dashboard, name='doctor_dashboard'),
    path('admin/', views.admin_dashboard, name='admin_dashboard'),
    path('admin/login/', views.admin_login_view, name='admin_login'),
    path('dashboard/admin/', RedirectView.as_view(pattern_name='admin_dashboard', permanent=False)),
    path(
        'admin/doctors/<int:doctor_id>/toggle/',
        views.toggle_doctor_approval,
        name='toggle_doctor_approval',
    ),
]
