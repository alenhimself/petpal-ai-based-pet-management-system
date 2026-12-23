from datetime import date, time

from django.contrib import messages
from django.db import IntegrityError, transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from accounts.models import DoctorProfile, User
from accounts.views import role_required
from bookings.models import Appointment

from .forms import DoctorSlotForm, PrescriptionForm
from .models import DoctorSlot, Prescription


STANDARD_DAY_TIMES = [
    time(10, 0),
    time(10, 30),
    time(11, 0),
    time(16, 0),
    time(16, 30),
]


@role_required([User.Role.DOCTOR])
@require_POST
def create_slot(request):
    profile = get_object_or_404(DoctorProfile, user=request.user)
    form = DoctorSlotForm(request.POST)
    if not form.is_valid():
        err = next(iter(form.errors.values()))[0] if form.errors else 'Invalid slot date or time.'
        messages.error(request, err)
        return redirect('doctor_dashboard')

    try:
        DoctorSlot.objects.create(
            doctor=profile,
            slot_date=form.cleaned_data['slot_date'],
            slot_time=form.cleaned_data['slot_time'],
        )
        messages.success(request, 'Time slot opened for booking.')
    except IntegrityError:
        messages.error(request, 'You already have a slot at that date and time.')
    return redirect('doctor_dashboard')


@role_required([User.Role.DOCTOR])
@require_POST
def generate_standard_slots(request):
    profile = get_object_or_404(DoctorProfile, user=request.user)
    raw_date = (request.POST.get('preset_date') or '').strip()
    try:
        target_date = date.fromisoformat(raw_date)
        if target_date < timezone.localdate():
            raise ValueError('Past date')
    except ValueError:
        messages.error(request, 'Choose today or a future date to generate slots.')
        return redirect('doctor_dashboard')

    created = 0
    for t in STANDARD_DAY_TIMES:
        _, was_created = DoctorSlot.objects.get_or_create(
            doctor=profile,
            slot_date=target_date,
            slot_time=t,
            defaults={'is_available': True},
        )
        if was_created:
            created += 1

    if created:
        messages.success(request, f'Added {created} open slot(s) for {target_date:%d %b %Y}.')
    else:
        messages.info(request, f'All standard slots for {target_date:%d %b %Y} already exist.')
    return redirect('doctor_dashboard')


@role_required([User.Role.DOCTOR])
@require_POST
def delete_slot(request, slot_id):
    profile = get_object_or_404(DoctorProfile, user=request.user)
    slot = get_object_or_404(DoctorSlot, pk=slot_id, doctor=profile)
    if not slot.is_available or slot.appointments.exclude(status=Appointment.Status.CANCELLED).exists():
        messages.error(request, 'Cannot remove a slot that already has an active appointment.')
        return redirect('doctor_dashboard')
    slot.delete()
    messages.info(request, 'Time slot removed.')
    return redirect('doctor_dashboard')


@role_required([User.Role.DOCTOR])
@require_POST
@transaction.atomic
def update_appointment_status(request, appointment_id):
    profile = get_object_or_404(DoctorProfile, user=request.user)
    appt = get_object_or_404(
        Appointment.objects.select_related('slot', 'transaction'),
        pk=appointment_id,
        doctor=profile,
    )
    new_status = request.POST.get('status', '').strip()
    if new_status not in (Appointment.Status.CONFIRMED, Appointment.Status.COMPLETED, Appointment.Status.CANCELLED):
        messages.error(request, 'Invalid appointment status.')
        return redirect('doctor_dashboard')

    appt.status = new_status
    appt.save(update_fields=['status'])
    if new_status == Appointment.Status.CANCELLED:
        appt.slot.is_available = True
        appt.slot.save(update_fields=['is_available'])
        if hasattr(appt, 'transaction') and appt.transaction:
            appt.transaction.status = 'refunded'
            appt.transaction.save(update_fields=['status'])

    messages.success(request, f'{appt.booking_code} marked as {appt.get_status_display()}.')
    return redirect('doctor_dashboard')


@role_required([User.Role.DOCTOR])
@transaction.atomic
def issue_prescription(request, appointment_id):
    profile = get_object_or_404(DoctorProfile, user=request.user)
    appt = get_object_or_404(
        Appointment.objects.select_related('pet', 'owner', 'slot'),
        pk=appointment_id,
        doctor=profile,
    )
    existing = Prescription.objects.filter(appointment=appt).first()
    form = PrescriptionForm(request.POST or None, instance=existing)
    if request.method == 'POST' and form.is_valid():
        rx = form.save(commit=False)
        rx.appointment = appt
        rx.doctor = profile
        rx.save()
        if appt.status != Appointment.Status.COMPLETED:
            appt.status = Appointment.Status.COMPLETED
            appt.save(update_fields=['status'])
        messages.success(request, f'Digital prescription saved for {appt.pet.name}.')
        return redirect('doctor_dashboard')

    return render(request, 'doctors/prescription_form.html', {
        'appointment': appt,
        'form': form,
        'existing': existing,
    })
