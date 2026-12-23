from django.urls import path

from . import views

urlpatterns = [
    path('doctor/slots/add/', views.create_slot, name='doctor_create_slot'),
    path('doctor/slots/generate/', views.generate_standard_slots, name='doctor_generate_slots'),
    path('doctor/slots/<int:slot_id>/delete/', views.delete_slot, name='doctor_delete_slot'),
    path('doctor/appointments/<int:appointment_id>/status/', views.update_appointment_status, name='doctor_update_appointment_status'),
    path('doctor/appointments/<int:appointment_id>/prescription/', views.issue_prescription, name='doctor_issue_prescription'),
]
