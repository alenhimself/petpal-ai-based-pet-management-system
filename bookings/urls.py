from django.urls import path

from . import views

urlpatterns = [
    path('appointments/', views.appointment_list, name='appointment_list'),
    path('appointments/book/', views.book_appointment, name='book_appointment'),
    path('appointments/<str:booking_code>/', views.appointment_detail, name='appointment_detail'),
    path('appointments/<str:booking_code>/cancel/', views.cancel_appointment, name='cancel_appointment'),
]
