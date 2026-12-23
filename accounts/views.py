from decimal import Decimal
from functools import wraps

from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import Sum
from django.http import HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from .forms import DoctorRegistrationForm, LoginForm, OwnerRegistrationForm
from .models import DoctorProfile, OwnerProfile, User


def role_required(allowed_roles, require_approved=True, login_url=None):
    """Restrict a view to specific Petpal user roles."""
    def decorator(view_func):
        @wraps(view_func)
        @login_required(login_url=login_url)
        def wrapped(request, *args, **kwargs):
            user = request.user
            if user.is_superuser and User.Role.ADMIN in allowed_roles:
                return view_func(request, *args, **kwargs)
            if user.role not in allowed_roles:
                return render(
                    request,
                    'accounts/forbidden.html',
                    {'is_admin_route': User.Role.ADMIN in allowed_roles},
                    status=403,
                )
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


def _consume_pending_cart_item(request, user):
    pending_id = request.session.pop('pending_cart_product_id', None)
    if pending_id and user.is_owner:
        from store.views import add_product_to_owner_cart
        ok, msg = add_product_to_owner_cart(user, pending_id)
        if ok:
            messages.success(request, msg)
        else:
            messages.error(request, msg)
        return True
    return False


def login_view(request):
    if request.user.is_authenticated:
        return _redirect_for_role(request.user)

    next_url = request.POST.get('next') or request.GET.get('next', '')
    form = LoginForm(request.POST or None, request=request)
    if request.method == 'POST' and form.is_valid():
        user = form.get_user()
        login(request, user)
        messages.success(request, f'Welcome back, {user.username}.')
        added_pending = _consume_pending_cart_item(request, user)
        if added_pending:
            return redirect('store_cart')
        if next_url and url_has_allowed_host_and_scheme(next_url, allowed_hosts={request.get_host()}):
            return redirect(next_url)
        return _redirect_for_role(user)

    return render(request, 'accounts/login.html', {'form': form, 'next': next_url})


def admin_login_view(request):
    """Dedicated login gate for manual /admin/ access; blocks non-admin roles."""
    if request.user.is_authenticated:
        if request.user.is_admin_role:
            return redirect('admin_dashboard')
        return render(request, 'accounts/forbidden.html', {'is_admin_route': True}, status=403)

    next_url = request.POST.get('next') or request.GET.get('next', '')
    form = LoginForm(request.POST or None, request=request)
    if request.method == 'POST' and form.is_valid():
        user = form.get_user()
        if not user.is_admin_role:
            form.add_error(None, 'Administrator credentials required.')
        else:
            login(request, user)
            messages.success(request, f'Signed in as administrator ({user.username}).')
            if next_url and url_has_allowed_host_and_scheme(next_url, allowed_hosts={request.get_host()}):
                return redirect(next_url)
            return redirect('admin_dashboard')

    return render(request, 'accounts/admin_login.html', {'form': form, 'next': next_url})


def register_owner(request):
    if request.user.is_authenticated:
        return _redirect_for_role(request.user)

    form = OwnerRegistrationForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        user = form.save()
        login(request, user)
        messages.success(request, 'Account created. Welcome to Petpal.')
        if _consume_pending_cart_item(request, user):
            return redirect('store_cart')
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
    next_url = request.POST.get('next', '')
    logout(request)
    messages.info(request, 'Signed out.')
    if next_url and url_has_allowed_host_and_scheme(next_url, allowed_hosts={request.get_host()}):
        return redirect(next_url)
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
    from pets.models import Pet
    from store.models import CartItem, Order

    profile = OwnerProfile.objects.filter(user=request.user).first()
    pets = list(Pet.objects.filter(owner=profile)[:6]) if profile else []
    pet_count = Pet.objects.filter(owner=profile).count() if profile else 0
    recent_orders = (
        Order.objects.filter(owner=profile).select_related('transaction')[:5]
        if profile else []
    )
    order_count = Order.objects.filter(owner=profile).count() if profile else 0
    cart_count = (
        sum(CartItem.objects.filter(owner=profile).values_list('quantity', flat=True))
        if profile else 0
    )
    return render(request, 'accounts/dashboard_owner.html', {
        'profile': profile,
        'pets': pets,
        'pet_count': pet_count,
        'order_count': order_count,
        'cart_count': cart_count,
        'recent_orders': recent_orders,
    })


@role_required([User.Role.DOCTOR])
def doctor_dashboard(request):
    profile = DoctorProfile.objects.filter(user=request.user).first()
    return render(request, 'accounts/dashboard_doctor.html', {'profile': profile})


@role_required([User.Role.ADMIN], login_url='admin_login')
def admin_dashboard(request):
    from store.forms import ProductForm
    from store.models import Order, Product, Transaction

    doctors = DoctorProfile.objects.select_related('user').order_by('is_approved', '-created_at')
    owners = OwnerProfile.objects.select_related('user').order_by('-created_at')
    products = Product.objects.all()
    orders = Order.objects.select_related('owner', 'transaction').prefetch_related('items__product')[:20]
    transactions = Transaction.objects.select_related('owner', 'order')[:20]
    revenue = Transaction.objects.filter(status=Transaction.Status.PAID).aggregate(total=Sum('amount'))['total'] or Decimal('0.00')

    context = {
        'doctors': doctors,
        'owners': owners,
        'total_owners': owners.count(),
        'total_doctors': doctors.count(),
        'pending_doctors': doctors.filter(is_approved=False).count(),
        'approved_doctors': doctors.filter(is_approved=True).count(),
        'products': products,
        'active_products': products.filter(is_active=True).count(),
        'low_stock_products': products.filter(stock_qty__lte=5).count(),
        'product_form': ProductForm(),
        'orders': orders,
        'order_statuses': Order.Status.choices,
        'transactions': transactions,
        'store_revenue': revenue,
    }
    return render(request, 'accounts/dashboard_admin.html', context)


@role_required([User.Role.ADMIN], login_url='admin_login')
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
