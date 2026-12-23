from datetime import time, timedelta
from decimal import Decimal

from django.test import Client, TestCase
from django.urls import reverse
from django.utils import timezone

from accounts.models import DoctorProfile, OwnerProfile, User
from doctors.models import DoctorSlot, Prescription
from pets.models import Pet
from store.models import Transaction

from .models import Appointment


class BookingsAndDoctorWorkflowTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.owner_user = User.objects.create_user(
            username='dogo',
            email='dogo@example.com',
            password='SafeOwnerPass!2026',
            role=User.Role.OWNER,
            is_approved=True,
        )
        self.owner = OwnerProfile.objects.create(
            user=self.owner_user,
            full_name='Dogo Owner',
            address='Kochi, Kerala - 682006',
        )
        self.pet = Pet.objects.create(
            owner=self.owner,
            name='Dany',
            species=Pet.Species.DOG,
            breed='Labrador Retriever',
        )

        self.doctor_user = User.objects.create_user(
            username='drsam',
            email='drsam@clinic.local',
            password='SafeVetPass!2026',
            role=User.Role.DOCTOR,
            is_approved=True,
        )
        self.doctor = DoctorProfile.objects.create(
            user=self.doctor_user,
            full_name='Dr. Samuel',
            specialization='General Veterinary Care',
            consultation_fee=Decimal('500.00'),
            is_approved=True,
        )
        self.future_date = timezone.localdate() + timedelta(days=2)

    def test_doctor_generates_slots_and_owner_books_without_double_booking(self):
        self.client.force_login(self.doctor_user)
        gen_res = self.client.post(
            reverse('doctor_generate_slots'),
            {'preset_date': self.future_date.isoformat()},
            HTTP_HOST='127.0.0.1',
        )
        self.assertRedirects(gen_res, reverse('doctor_dashboard'), fetch_redirect_response=False)
        self.assertEqual(DoctorSlot.objects.filter(doctor=self.doctor, slot_date=self.future_date).count(), 5)

        slot = DoctorSlot.objects.filter(doctor=self.doctor, slot_time=time(10, 0)).first()

        # Owner books slot
        self.client.force_login(self.owner_user)
        book_res = self.client.post(
            reverse('book_appointment'),
            {
                'pet': self.pet.pk,
                'service_type': Appointment.ServiceType.CONSULTATION,
                'notes': 'Annual skin checkup',
                'slot_id': slot.pk,
            },
            HTTP_HOST='127.0.0.1',
            follow=True,
        )
        self.assertEqual(book_res.status_code, 200)
        slot.refresh_from_db()
        self.assertFalse(slot.is_available)

        appt = Appointment.objects.get(slot=slot)
        self.assertEqual(appt.fee, Decimal('500.00'))
        self.assertTrue(Transaction.objects.filter(appointment=appt, status=Transaction.Status.PAID).exists())
        self.assertContains(book_res, appt.booking_code)

        # Attempting to double-book the same slot fails
        second_res = self.client.post(
            reverse('book_appointment'),
            {
                'pet': self.pet.pk,
                'service_type': Appointment.ServiceType.CONSULTATION,
                'slot_id': slot.pk,
            },
            HTTP_HOST='127.0.0.1',
        )
        self.assertRedirects(second_res, reverse('book_appointment'), fetch_redirect_response=False)
        self.assertEqual(Appointment.objects.filter(slot=slot).count(), 1)

        # Doctor issues prescription and completes appointment
        self.client.force_login(self.doctor_user)
        rx_res = self.client.post(
            reverse('doctor_issue_prescription', args=[appt.pk]),
            {
                'diagnosis': 'Mild seasonal coat dryness',
                'medications': 'Omega-3 supplement 5ml daily',
                'instructions': 'Review in 14 days',
            },
            HTTP_HOST='127.0.0.1',
        )
        self.assertRedirects(rx_res, reverse('doctor_dashboard'), fetch_redirect_response=False)
        appt.refresh_from_db()
        self.assertEqual(appt.status, Appointment.Status.COMPLETED)
        self.assertTrue(Prescription.objects.filter(appointment=appt).exists())

        # Owner sees prescription on appointment detail
        self.client.force_login(self.owner_user)
        detail = self.client.get(reverse('appointment_detail', args=[appt.booking_code]), HTTP_HOST='127.0.0.1')
        self.assertEqual(detail.status_code, 200)
        self.assertContains(detail, 'Mild seasonal coat dryness')

    def test_cancel_appointment_releases_slot_for_rebooking(self):
        slot = DoctorSlot.objects.create(
            doctor=self.doctor,
            slot_date=self.future_date,
            slot_time=time(11, 0),
        )
        self.client.force_login(self.owner_user)
        self.client.post(
            reverse('book_appointment'),
            {'pet': self.pet.pk, 'service_type': 'vaccination', 'slot_id': slot.pk},
            HTTP_HOST='127.0.0.1',
        )
        appt = Appointment.objects.get(slot=slot)

        cancel_res = self.client.post(
            reverse('cancel_appointment', args=[appt.booking_code]),
            HTTP_HOST='127.0.0.1',
        )
        self.assertRedirects(cancel_res, reverse('appointment_list'), fetch_redirect_response=False)

        appt.refresh_from_db()
        slot.refresh_from_db()
        self.assertEqual(appt.status, Appointment.Status.CANCELLED)
        self.assertTrue(slot.is_available)
        self.assertEqual(appt.transaction.status, Transaction.Status.REFUNDED)

        # Slot can now be re-booked cleanly
        rebook = self.client.post(
            reverse('book_appointment'),
            {'pet': self.pet.pk, 'service_type': 'consultation', 'slot_id': slot.pk},
            HTTP_HOST='127.0.0.1',
        )
        self.assertEqual(rebook.status_code, 302)
        self.assertEqual(Appointment.objects.filter(slot=slot, status=Appointment.Status.CONFIRMED).count(), 1)

    def test_owner_can_update_profile_details(self):
        self.client.force_login(self.owner_user)
        res = self.client.post(
            reverse('edit_owner_profile'),
            {
                'full_name': 'Dogo Nair',
                'phone': '9876500001',
                'street': 'Edappally',
                'city': 'Kochi',
                'state': 'Kerala',
                'zip_code': '682024',
            },
            HTTP_HOST='127.0.0.1',
            follow=True,
        )
        self.assertEqual(res.status_code, 200)
        self.owner.refresh_from_db()
        self.assertEqual(self.owner.phone, '9876500001')
        self.assertEqual(self.owner.address, 'Edappally, Kochi, Kerala - 682024')
