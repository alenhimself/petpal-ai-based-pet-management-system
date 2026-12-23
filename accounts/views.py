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

from .forms import DoctorRegistrationForm, LoginForm, OwnerProfileForm, OwnerRegistrationForm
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
    from django.utils import timezone
    from bookings.models import Appointment
    from pets.models import Pet
    from store.models import CartItem, Order

    profile = OwnerProfile.objects.filter(user=request.user).first()
    pets = list(Pet.objects.filter(owner=profile)[:6]) if profile else []
    pet_count = Pet.objects.filter(owner=profile).count() if profile else 0
    upcoming_visits = (
        list(
            Appointment.objects.filter(owner=profile)
            .exclude(status=Appointment.Status.CANCELLED)
            .select_related('pet', 'doctor', 'slot', 'prescription')
            .order_by('slot__slot_date', 'slot__slot_time')[:5]
        )
        if profile else []
    )
    visit_count = (
        Appointment.objects.filter(
            owner=profile,
            slot__slot_date__gte=timezone.localdate(),
        ).exclude(status__in=[Appointment.Status.CANCELLED, Appointment.Status.COMPLETED]).count()
        if profile else 0
    )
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
        'upcoming_visits': upcoming_visits,
        'visit_count': visit_count,
        'order_count': order_count,
        'cart_count': cart_count,
        'recent_orders': recent_orders,
    })


@role_required([User.Role.OWNER])
def edit_owner_profile(request):
    from store.views import _parse_owner_address

    profile, _ = OwnerProfile.objects.get_or_create(
        user=request.user,
        defaults={'full_name': request.user.username},
    )
    initial = {
        'full_name': profile.full_name,
        'phone': profile.phone,
        **_parse_owner_address(profile.address),
    }
    form = OwnerProfileForm(request.POST or None, initial=initial)
    if request.method == 'POST' and form.is_valid():
        profile.full_name = form.cleaned_data['full_name'].strip()
        profile.phone = form.cleaned_data.get('phone', '').strip()
        profile.address = form.composed_address()
        profile.save(update_fields=['full_name', 'phone', 'address'])
        messages.success(request, 'Profile details updated.')
        return redirect('owner_dashboard')
    return render(request, 'accounts/edit_owner_profile.html', {'form': form, 'profile': profile})


@role_required([User.Role.DOCTOR])
def doctor_dashboard(request):
    from django.utils import timezone
    from bookings.models import Appointment
    from doctors.forms import DoctorSlotForm
    from doctors.models import DoctorSlot, Prescription

    profile = DoctorProfile.objects.filter(user=request.user).first()
    today = timezone.localdate()
    slots = (
        list(DoctorSlot.objects.filter(doctor=profile, slot_date__gte=today).order_by('slot_date', 'slot_time'))
        if profile else []
    )
    appointments = (
        list(
            Appointment.objects.filter(doctor=profile)
            .select_related('pet', 'owner', 'slot', 'prescription')
            .order_by('slot__slot_date', 'slot__slot_time')
        )
        if profile else []
    )
    open_slot_count = sum(1 for s in slots if s.is_available)
    queue_count = sum(1 for a in appointments if a.status in (Appointment.Status.PENDING, Appointment.Status.CONFIRMED))
    completed_count = sum(1 for a in appointments if a.status == Appointment.Status.COMPLETED)
    rx_count = Prescription.objects.filter(doctor=profile).count() if profile else 0

    return render(request, 'accounts/dashboard_doctor.html', {
        'profile': profile,
        'slots': slots,
        'appointments': appointments,
        'slot_form': DoctorSlotForm(initial={'slot_date': today}),
        'today_iso': today.isoformat(),
        'open_slot_count': open_slot_count,
        'queue_count': queue_count,
        'completed_count': completed_count,
        'rx_count': rx_count,
    })


def _extract_location_label(address):
    raw = (address or '').strip()
    if not raw:
        return 'Not specified'
    main = raw.rsplit(' - ', 1)[0].strip()
    parts = [p.strip() for p in main.split(',') if p.strip()]
    if len(parts) >= 3:
        return f'{parts[-2]}, {parts[-1]}'
    if len(parts) == 2:
        return parts[-1]
    return parts[0] if parts else 'Not specified'


@role_required([User.Role.ADMIN], login_url='admin_login')
def admin_dashboard(request):
    from collections import Counter
    from urllib.parse import urlencode
    from django.db.models import Count, F
    from django.urls import reverse
    from pets.models import Pet
    from store.forms import ProductForm
    from store.models import Order, OrderItem, Product, Transaction

    CHART_COLORS = ['#0071e3', '#34c759', '#ff9f0a', '#af52de', '#5ac8fa', '#ff375f']

    active_tab = request.GET.get('tab', 'overview').strip()
    valid_tabs = {'overview', 'doctors', 'store', 'orders', 'users'}
    if active_tab not in valid_tabs:
        active_tab = 'overview'

    filter_breed = request.GET.get('breed', '').strip()
    filter_location = request.GET.get('location', '').strip()

    doctors = DoctorProfile.objects.select_related('user').order_by('is_approved', '-created_at')
    all_owners = list(OwnerProfile.objects.select_related('user').annotate(pet_total=Count('pets')).order_by('-created_at'))
    all_pets = list(Pet.objects.select_related('owner').all())
    products = Product.objects.all()
    orders = Order.objects.select_related('owner', 'transaction').prefetch_related('items__product')[:25]
    transactions = Transaction.objects.select_related('owner', 'order')[:25]
    revenue = Transaction.objects.filter(status=Transaction.Status.PAID).aggregate(total=Sum('amount'))['total'] or Decimal('0.00')

    # Pet & Breed Analytics + Donut Data
    total_pets = len(all_pets)
    dog_count = sum(1 for p in all_pets if p.species == Pet.Species.DOG)
    cat_count = sum(1 for p in all_pets if p.species == Pet.Species.CAT)
    pending_ai_breeds = sum(1 for p in all_pets if not (p.breed and p.breed.strip()))
    dog_pct = round((dog_count / total_pets) * 100) if total_pets else 0
    cat_pct = (100 - dog_pct) if total_pets else 0

    breed_counter = Counter()
    for pet in all_pets:
        label = pet.breed.strip() if pet.breed and pet.breed.strip() else 'Breed Pending AI'
        breed_counter[label] += 1

    admin_url = reverse('admin_dashboard')
    breed_slices = []
    for idx, (name, count) in enumerate(breed_counter.most_common(6)):
        pct = round((count / total_pets) * 100, 1) if total_pets else 0
        breed_slices.append({
            'label': name,
            'count': count,
            'pct': pct,
            'unit': 'pet' if count == 1 else 'pets',
            'color': CHART_COLORS[idx % len(CHART_COLORS)],
            'url': f"{admin_url}?{urlencode({'tab': 'users', 'breed': name})}",
        })

    # Location Analytics + Donut Data
    total_owners = len(all_owners)
    loc_counter = Counter(_extract_location_label(o.address) for o in all_owners)
    location_slices = []
    for idx, (loc, count) in enumerate(loc_counter.most_common(6)):
        pct = round((count / total_owners) * 100, 1) if total_owners else 0
        location_slices.append({
            'label': loc,
            'count': count,
            'pct': pct,
            'unit': 'user' if count == 1 else 'users',
            'color': CHART_COLORS[idx % len(CHART_COLORS)],
            'url': f"{admin_url}?{urlencode({'tab': 'users', 'location': loc})}",
        })

    # Store Category Analytics (Revenue if orders exist, else active stock units)
    cat_labels = dict(Product.Category.choices)
    cat_sales = list(
        OrderItem.objects
        .values('product__category')
        .annotate(val=Sum(F('quantity') * F('unit_price')), units=Sum('quantity'))
        .order_by('-val')
    )
    if cat_sales:
        cat_mode = 'sales'
        total_cat_val = sum((float(c['val']) for c in cat_sales), 0.0) or 1.0
        category_slices = [
            {
                'label': cat_labels.get(c['product__category'], c['product__category']),
                'count': int(c['units']),
                'display': f"₹{c['val']:.2f}",
                'pct': round((float(c['val']) / total_cat_val) * 100, 1),
                'unit': 'sold',
                'color': CHART_COLORS[idx % len(CHART_COLORS)],
                'url': f"{admin_url}?tab=store",
            }
            for idx, c in enumerate(cat_sales)
        ]
    else:
        cat_mode = 'stock'
        cat_stock = list(
            products.filter(is_active=True)
            .values('category')
            .annotate(units=Sum('stock_qty'))
            .order_by('-units')
        )
        total_stock_units = sum((c['units'] or 0 for c in cat_stock), 0) or 1
        category_slices = [
            {
                'label': cat_labels.get(c['category'], c['category']),
                'count': int(c['units'] or 0),
                'display': f"{int(c['units'] or 0)} units",
                'pct': round(((c['units'] or 0) / total_stock_units) * 100, 1),
                'unit': 'in stock',
                'color': CHART_COLORS[idx % len(CHART_COLORS)],
                'url': f"{admin_url}?tab=store",
            }
            for idx, c in enumerate(cat_stock)
        ]

    # Top Selling & Low Stock
    top_selling = list(
        OrderItem.objects
        .values('product__name')
        .annotate(units=Sum('quantity'), rev=Sum(F('quantity') * F('unit_price')))
        .order_by('-units')[:5]
    )
    max_units = max((item['units'] for item in top_selling), default=1)
    for item in top_selling:
        item['pct'] = round((item['units'] / max_units) * 100)

    order_status_counts = {
        label: Order.objects.filter(status=val).count()
        for val, label in Order.Status.choices
    }
    low_stock_list = list(products.filter(stock_qty__lte=5).order_by('stock_qty')[:6])

    # Users & Pets tab filtering when clicked from pie charts
    filtered_owners = all_owners
    if filter_location:
        filtered_owners = [o for o in all_owners if _extract_location_label(o.address) == filter_location]

    filtered_pets = all_pets
    if filter_breed:
        if filter_breed == 'Breed Pending AI':
            filtered_pets = [p for p in all_pets if not (p.breed and p.breed.strip())]
        else:
            filtered_pets = [p for p in all_pets if (p.breed or '').strip() == filter_breed]

    context = {
        'active_tab': active_tab,
        'filter_breed': filter_breed,
        'filter_location': filter_location,
        'doctors': doctors,
        'owners': filtered_owners,
        'pets': filtered_pets[:40],
        'total_owners': total_owners,
        'total_pets': total_pets,
        'dog_count': dog_count,
        'cat_count': cat_count,
        'dog_pct': dog_pct,
        'cat_pct': cat_pct,
        'pending_ai_breeds': pending_ai_breeds,
        'breed_slices': breed_slices,
        'location_slices': location_slices,
        'category_slices': category_slices,
        'cat_mode': cat_mode,
        'total_doctors': doctors.count(),
        'pending_doctors': doctors.filter(is_approved=False).count(),
        'approved_doctors': doctors.filter(is_approved=True).count(),
        'products': products,
        'active_products': products.filter(is_active=True).count(),
        'low_stock_products': products.filter(stock_qty__lte=5).count(),
        'low_stock_list': low_stock_list,
        'product_form': ProductForm(),
        'orders': orders,
        'total_orders': Order.objects.count(),
        'order_statuses': Order.Status.choices,
        'order_status_counts': order_status_counts,
        'top_selling': top_selling,
        'transactions': transactions,
        'store_revenue': revenue,
    }
    return render(request, 'accounts/dashboard_admin.html', context)


@role_required([User.Role.ADMIN], login_url='admin_login')
@require_POST
@transaction.atomic
def toggle_doctor_approval(request, doctor_id):
    from django.urls import reverse

    doctor_profile = get_object_or_404(DoctorProfile.objects.select_related('user'), pk=doctor_id)
    new_state = not doctor_profile.is_approved
    doctor_profile.is_approved = new_state
    doctor_profile.save(update_fields=['is_approved'])
    doctor_profile.user.is_approved = new_state
    doctor_profile.user.save(update_fields=['is_approved'])
    status_label = 'approved' if new_state else 'set back to pending'
    messages.success(request, f'{doctor_profile} {status_label}.')
    tab = request.POST.get('tab', '').strip()
    if tab in {'overview', 'doctors', 'store', 'orders', 'users'}:
        return redirect(f"{reverse('admin_dashboard')}?tab={tab}")
    return redirect('admin_dashboard')
