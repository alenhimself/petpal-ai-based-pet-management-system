from django.urls import path

from . import views

urlpatterns = [
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('register/', views.register_owner, name='register_owner'),
    path('register/doctor/', views.register_doctor, name='register_doctor'),
    path('pending-approval/', views.pending_approval, name='pending_approval'),
    path('dashboard/', views.dashboard_redirect, name='dashboard'),
    path('dashboard/owner/', views.owner_dashboard, name='owner_dashboard'),
    path('dashboard/doctor/', views.doctor_dashboard, name='doctor_dashboard'),
    path('dashboard/admin/', views.admin_dashboard, name='admin_dashboard'),
    path(
        'dashboard/admin/doctors/<int:doctor_id>/toggle/',
        views.toggle_doctor_approval,
        name='toggle_doctor_approval',
    ),
]
