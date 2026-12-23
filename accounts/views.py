from functools import wraps

from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.http import HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .forms import DoctorRegistrationForm, LoginForm, OwnerRegistrationForm
from .models import DoctorProfile, OwnerProfile, User


def role_required(allowed_roles, require_approved=True):
    """Restrict a view to specific Petpal user roles."""
    def decorator(view_func):
        @wraps(view_func)
        @login_required
        def wrapped(request, *args, **kwargs):
            user = request.user
            if user.is_superuser and User.Role.ADMIN in allowed_roles:
                return view_func(request, *args, **kwargs)
            if user.role not in allowed_roles:
                return HttpResponseForbidden('You do not have permission to view this page.')
            if require_approved and user.role == User.Role.DOCTOR and not user.is_approved:
                return redirect('pending_approval')
            return view_func(request, *args, **kwargs)
        return wrapped
    return decorator


def _redirect_for_role(user):
    if user.is_admin_role:
        return redirect('admin_dashboard')
    if user.is_doctor:
        if not user.is_approved:
            return redirect('pending_approval')
        return redirect('doctor_dashboard')
    return redirect('owner_dashboard')


def login_view(request):
    if request.user.is_authenticated:
        return _redirect_for_role(request.user)

    form = LoginForm(request.POST or None, request=request)
    if request.method == 'POST' and form.is_valid():
        user = form.get_user()
        login(request, user)
        messages.success(request, f'Welcome back, {user.username}.')
        return _redirect_for_role(user)

    return render(request, 'accounts/login.html', {'form': form})


def register_owner(request):
    if request.user.is_authenticated:
        return _redirect_for_role(request.user)

    form = OwnerRegistrationForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        user = form.save()
        login(request, user)
        messages.success(request, 'Account created. Welcome to Petpal.')
        return redirect('owner_dashboard')

    return render(request, 'accounts/register_owner.html', {'form': form})


def register_doctor(request):
    if request.user.is_authenticated:
        return _redirect_for_role(request.user)

    form = DoctorRegistrationForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        user = form.save()
        login(request, user)
        messages.info(request, 'Application submitted. An admin will review your account shortly.')
        return redirect('pending_approval')

    return render(request, 'accounts/register_doctor.html', {'form': form})


@require_POST
def logout_view(request):
    logout(request)
    messages.info(request, 'Signed out.')
    return redirect('home')


@login_required
def dashboard_redirect(request):
    return _redirect_for_role(request.user)


@login_required
def pending_approval(request):
    if not request.user.is_doctor:
        return _redirect_for_role(request.user)
    if request.user.is_approved:
        return redirect('doctor_dashboard')
    profile = DoctorProfile.objects.filter(user=request.user).first()
    return render(request, 'accounts/pending_approval.html', {'profile': profile})


@role_required([User.Role.OWNER])
def owner_dashboard(request):
    profile = OwnerProfile.objects.filter(user=request.user).first()
    return render(request, 'accounts/dashboard_owner.html', {'profile': profile})


@role_required([User.Role.DOCTOR])
def doctor_dashboard(request):
    profile = DoctorProfile.objects.filter(user=request.user).first()
    return render(request, 'accounts/dashboard_doctor.html', {'profile': profile})


@role_required([User.Role.ADMIN])
def admin_dashboard(request):
    doctors = DoctorProfile.objects.select_related('user').order_by('is_approved', '-created_at')
    owners = OwnerProfile.objects.select_related('user').order_by('-created_at')
    context = {
        'doctors': doctors,
        'owners': owners,
        'total_owners': owners.count(),
        'total_doctors': doctors.count(),
        'pending_doctors': doctors.filter(is_approved=False).count(),
        'approved_doctors': doctors.filter(is_approved=True).count(),
    }
    return render(request, 'accounts/dashboard_admin.html', context)


@role_required([User.Role.ADMIN])
@require_POST
@transaction.atomic
def toggle_doctor_approval(request, doctor_id):
    doctor_profile = get_object_or_404(DoctorProfile.objects.select_related('user'), pk=doctor_id)
    new_state = not doctor_profile.is_approved
    doctor_profile.is_approved = new_state
    doctor_profile.save(update_fields=['is_approved'])
    doctor_profile.user.is_approved = new_state
    doctor_profile.user.save(update_fields=['is_approved'])
    status_label = 'approved' if new_state else 'set back to pending'
    messages.success(request, f'{doctor_profile} {status_label}.')
    return redirect('admin_dashboard')
