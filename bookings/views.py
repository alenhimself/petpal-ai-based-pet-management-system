from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import IntegrityError, transaction
from django.http import HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from accounts.models import DoctorProfile, OwnerProfile, User
from accounts.views import role_required
from doctors.models import DoctorSlot
from store.models import Transaction

from .forms import AppointmentBookingForm
from .models import Appointment


def _get_owner(user):
    profile, _ = OwnerProfile.objects.get_or_create(
        user=user,
        defaults={'full_name': user.username},
    )
    return profile


@role_required([User.Role.OWNER])
def appointment_list(request):
    owner = _get_owner(request.user)
    appointments = owner.appointments.select_related('pet', 'doctor', 'slot', 'prescription', 'transaction')
    return render(request, 'bookings/appointment_list.html', {'appointments': appointments})


@role_required([User.Role.OWNER])
def book_appointment(request):
    owner = _get_owner(request.user)
    today = timezone.localdate()
    doctors = list(
        DoctorProfile.objects.filter(is_approved=True)
        .prefetch_related('slots')
        .order_by('full_name')
    )

    selected_doctor_id = request.GET.get('doctor', '').strip()
    selected_pet_id = request.GET.get('pet', '').strip()

    doctor_cards = []
    for doc in doctors:
        open_slots = [s for s in doc.slots.all() if s.is_available and s.slot_date >= today]
        doctor_cards.append({
            'doctor': doc,
            'open_slots': open_slots,
        })

    initial = {}
    if selected_pet_id.isdigit():
        initial['pet'] = int(selected_pet_id)

    form = AppointmentBookingForm(request.POST or None, owner=owner, initial=initial)

    if request.method == 'POST':
        slot_id = request.POST.get('slot_id', '').strip()
        if not slot_id.isdigit():
            messages.error(request, 'Please select an available veterinarian time slot.')
        elif form.is_valid():
            pet = form.cleaned_data['pet']
            try:
                with transaction.atomic():
                    slot = get_object_or_404(
                        DoctorSlot.objects.select_for_update().select_related('doctor'),
                        pk=int(slot_id),
                    )
                    if not slot.doctor.is_approved:
                        raise ValueError('This veterinarian is not currently accepting bookings.')
                    if not slot.is_available or slot.slot_date < today:
                        raise ValueError('That time slot was just booked. Please pick another slot.')

                    appt = Appointment.objects.create(
                        owner=owner,
                        pet=pet,
                        doctor=slot.doctor,
                        slot=slot,
                        service_type=form.cleaned_data['service_type'],
                        status=Appointment.Status.CONFIRMED,
                        fee=slot.doctor.consultation_fee,
                        notes=form.cleaned_data.get('notes', '').strip(),
                    )
                    slot.is_available = False
                    slot.save(update_fields=['is_available'])
                    Transaction.objects.create(
                        owner=owner,
                        ref_type=Transaction.RefType.APPOINTMENT,
                        appointment=appt,
                        amount=slot.doctor.consultation_fee,
                        status=Transaction.Status.PAID,
                    )
            except (ValueError, IntegrityError) as exc:
                messages.error(request, str(exc) or 'Could not reserve this slot. Please try another.')
                return redirect('book_appointment')

            messages.success(request, f'Appointment {appt.booking_code} confirmed for {pet.name}.')
            return redirect('appointment_detail', booking_code=appt.booking_code)

    return render(request, 'bookings/book_appointment.html', {
        'form': form,
        'doctor_cards': doctor_cards,
        'has_pets': owner.pets.exists(),
        'selected_doctor_id': int(selected_doctor_id) if selected_doctor_id.isdigit() else None,
    })


@login_required
def appointment_detail(request, booking_code):
    appt = get_object_or_404(
        Appointment.objects.select_related('owner__user', 'pet', 'doctor__user', 'slot', 'transaction'),
        booking_code=booking_code,
    )
    allowed = (
        request.user.is_admin_role
        or appt.owner.user_id == request.user.id
        or appt.doctor.user_id == request.user.id
    )
    if not allowed:
        return HttpResponseForbidden('You do not have permission to view this appointment.')

    prescription = getattr(appt, 'prescription', None)
    return render(request, 'bookings/appointment_detail.html', {
        'appointment': appt,
        'prescription': prescription,
    })


@role_required([User.Role.OWNER])
@require_POST
@transaction.atomic
def cancel_appointment(request, booking_code):
    owner = _get_owner(request.user)
    appt = get_object_or_404(
        Appointment.objects.select_related('slot', 'transaction'),
        booking_code=booking_code,
        owner=owner,
    )
    if appt.status == Appointment.Status.COMPLETED:
        messages.error(request, 'Completed appointments cannot be cancelled.')
        return redirect('appointment_detail', booking_code=appt.booking_code)

    if appt.status != Appointment.Status.CANCELLED:
        appt.status = Appointment.Status.CANCELLED
        appt.save(update_fields=['status'])
        appt.slot.is_available = True
        appt.slot.save(update_fields=['is_available'])
        if hasattr(appt, 'transaction') and appt.transaction:
            appt.transaction.status = Transaction.Status.REFUNDED
            appt.transaction.save(update_fields=['status'])
        messages.info(request, f'Appointment {appt.booking_code} cancelled and slot released.')
    return redirect('appointment_list')
