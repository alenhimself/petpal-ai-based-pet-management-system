from decimal import Decimal, InvalidOperation

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import IntegrityError, transaction
from django.db.models import F, Q
from django.http import HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST

from accounts.models import OwnerProfile, User
from accounts.views import role_required

from .forms import CheckoutForm, ProductForm
from .models import CartItem, Order, OrderItem, Product, Transaction


def _get_owner_profile(user):
    profile, _ = OwnerProfile.objects.get_or_create(
        user=user,
        defaults={'full_name': user.username},
    )
    return profile


def add_product_to_owner_cart(user, product_id):
    """Shared helper to add a single active, in-stock product to an owner's cart."""
    product = Product.objects.filter(pk=product_id, is_active=True).first()
    if not product:
        return False, 'Product is no longer available.'
    if product.stock_qty < 1:
        return False, f'{product.name} is currently out of stock.'

    owner = _get_owner_profile(user)
    cart_item, created = CartItem.objects.get_or_create(
        owner=owner,
        product=product,
        defaults={'quantity': 1},
    )
    if not created:
        if cart_item.quantity >= product.stock_qty:
            return False, f'Only {product.stock_qty} unit(s) of {product.name} available.'
        cart_item.quantity += 1
        cart_item.save(update_fields=['quantity'])
    return True, f'Added {product.name} to your cart.'


def store_catalog(request):
    products = Product.objects.filter(is_active=True)
    category = request.GET.get('category', '').strip()
    pet_type = request.GET.get('pet', '').strip()
    query = request.GET.get('q', '').strip()

    if category in dict(Product.Category.choices):
        products = products.filter(category=category)
    if pet_type in (Product.PetType.DOG, Product.PetType.CAT):
        products = products.filter(Q(pet_type=pet_type) | Q(pet_type=Product.PetType.ALL))
    if query:
        products = products.filter(
            Q(name__icontains=query) | Q(brand__icontains=query) | Q(description__icontains=query)
        )

    cart_count = 0
    if request.user.is_authenticated and request.user.is_owner:
        owner = OwnerProfile.objects.filter(user=request.user).first()
        if owner:
            cart_count = sum(owner.cart_items.values_list('quantity', flat=True))

    context = {
        'products': products,
        'categories': Product.Category.choices,
        'selected_category': category,
        'selected_pet': pet_type,
        'query': query,
        'cart_count': cart_count,
    }
    return render(request, 'store/catalog.html', context)


@require_POST
def add_to_cart(request, product_id):
    product = get_object_or_404(Product, pk=product_id, is_active=True)
    next_url = request.POST.get('next') or reverse('store_catalog')

    if not request.user.is_authenticated:
        request.session['pending_cart_product_id'] = product.pk
        messages.info(request, f'Sign in or create an account to add "{product.name}" to your cart.')
        return redirect(f"{reverse('login')}?next={reverse('store_cart')}")

    if not request.user.is_owner:
        return HttpResponseForbidden('Only pet owner accounts can place store orders.')

    ok, msg = add_product_to_owner_cart(request.user, product.pk)
    if ok:
        messages.success(request, msg)
    else:
        messages.error(request, msg)
    return redirect(next_url)


def _parse_owner_address(address_str):
    raw = (address_str or '').strip()
    if not raw:
        return {}
    zip_code = ''
    main = raw
    if ' - ' in raw:
        main, zip_code = raw.rsplit(' - ', 1)
    parts = [p.strip() for p in main.split(',') if p.strip()]
    if len(parts) >= 3:
        return {'street': ', '.join(parts[:-2]), 'city': parts[-2], 'state': parts[-1], 'zip_code': zip_code}
    if len(parts) == 2:
        return {'street': parts[0], 'city': parts[1], 'zip_code': zip_code}
    return {'street': raw, 'zip_code': zip_code}


@role_required([User.Role.OWNER])
def cart_view(request):
    owner = _get_owner_profile(request.user)
    items = list(owner.cart_items.select_related('product').order_by('product__name'))
    total = sum((item.subtotal for item in items), Decimal('0.00'))
    form = CheckoutForm(initial=_parse_owner_address(owner.address))
    return render(request, 'store/cart.html', {
        'items': items,
        'total': total,
        'form': form,
    })


@role_required([User.Role.OWNER])
@require_POST
def update_cart_item(request, item_id):
    owner = _get_owner_profile(request.user)
    item = get_object_or_404(CartItem.objects.select_related('product'), pk=item_id, owner=owner)
    action = request.POST.get('action', '')

    if action == 'remove':
        item.delete()
        messages.info(request, f'Removed {item.product.name} from cart.')
        return redirect('store_cart')

    new_qty = item.quantity
    if action == 'inc':
        new_qty += 1
    elif action == 'dec':
        new_qty -= 1

    if new_qty <= 0:
        item.delete()
        messages.info(request, f'Removed {item.product.name} from cart.')
    elif new_qty > item.product.stock_qty:
        messages.error(request, f'Only {item.product.stock_qty} unit(s) of {item.product.name} in stock.')
    else:
        item.quantity = new_qty
        item.save(update_fields=['quantity'])

    return redirect('store_cart')


@role_required([User.Role.OWNER])
@require_POST
def checkout_view(request):
    owner = _get_owner_profile(request.user)
    form = CheckoutForm(request.POST)
    if not form.is_valid():
        items = list(owner.cart_items.select_related('product'))
        total = sum((item.subtotal for item in items), Decimal('0.00'))
        return render(request, 'store/cart.html', {'items': items, 'total': total, 'form': form})

    try:
        with transaction.atomic():
            items = list(owner.cart_items.select_related('product'))
            if not items:
                messages.error(request, 'Your cart is empty.')
                return redirect('store_catalog')

            total_amount = Decimal('0.00')
            for item in items:
                updated = Product.objects.filter(
                    pk=item.product_id,
                    is_active=True,
                    stock_qty__gte=item.quantity,
                ).update(stock_qty=F('stock_qty') - item.quantity)
                if updated == 0:
                    raise ValueError(f'Insufficient stock for {item.product.name}.')
                total_amount += item.product.price * item.quantity

            total_amount = total_amount.quantize(Decimal('0.01'))
            order = Order.objects.create(
                owner=owner,
                total_amount=total_amount,
                status=Order.Status.PLACED,
                shipping_address=form.cleaned_data['shipping_address'].strip(),
            )
            OrderItem.objects.bulk_create([
                OrderItem(
                    order=order,
                    product=item.product,
                    quantity=item.quantity,
                    unit_price=item.product.price,
                )
                for item in items
            ])
            Transaction.objects.create(
                owner=owner,
                ref_type=Transaction.RefType.ORDER,
                order=order,
                amount=total_amount,
                status=Transaction.Status.PAID,
            )
            owner.cart_items.all().delete()
    except (ValueError, IntegrityError) as exc:
        messages.error(request, str(exc) or 'Could not complete checkout. Please verify stock.')
        return redirect('store_cart')

    messages.success(request, f'Order {order.order_number} placed. Stock updated and receipt generated.')
    return redirect('store_order_detail', order_number=order.order_number)


@role_required([User.Role.OWNER])
def order_list(request):
    owner = _get_owner_profile(request.user)
    orders = owner.orders.prefetch_related('items__product').select_related('transaction')
    return render(request, 'store/order_list.html', {'orders': orders})


@login_required
def order_detail(request, order_number):
    order = get_object_or_404(
        Order.objects.select_related('owner__user', 'transaction').prefetch_related('items__product'),
        order_number=order_number,
    )
    if not (request.user.is_admin_role or order.owner.user_id == request.user.id):
        return HttpResponseForbidden('You do not have permission to view this receipt.')
    return render(request, 'store/order_detail.html', {'order': order})


def _admin_redirect(request):
    tab = request.POST.get('tab', '').strip()
    if tab in {'overview', 'doctors', 'store', 'orders', 'users'}:
        return redirect(f"{reverse('admin_dashboard')}?tab={tab}")
    return redirect('admin_dashboard')


@role_required([User.Role.ADMIN], login_url='admin_login')
@require_POST
def admin_add_product(request):
    form = ProductForm(request.POST, request.FILES)
    if form.is_valid():
        product = form.save()
        messages.success(request, f'Added "{product.name}" (₹{product.price}) to store.')
    else:
        first_err = next(iter(form.errors.values()))[0] if form.errors else 'Please check product fields.'
        messages.error(request, f'Could not add product: {first_err}')
    return _admin_redirect(request)


@role_required([User.Role.ADMIN], login_url='admin_login')
@require_POST
def admin_update_product(request, product_id):
    product = get_object_or_404(Product, pk=product_id)
    try:
        price = Decimal(request.POST.get('price', '').strip())
        stock_qty = int(request.POST.get('stock_qty', '').strip())
        if price < 0 or stock_qty < 0:
            raise ValueError('Negative values are not allowed.')
    except (InvalidOperation, ValueError):
        messages.error(request, f'Invalid price or stock for {product.name}.')
        return _admin_redirect(request)

    product.price = price.quantize(Decimal('0.01'))
    product.stock_qty = stock_qty
    product.save(update_fields=['price', 'stock_qty'])
    messages.success(request, f'Updated {product.name} — ₹{product.price}, stock {product.stock_qty}.')
    return _admin_redirect(request)


@role_required([User.Role.ADMIN], login_url='admin_login')
@require_POST
def admin_toggle_product(request, product_id):
    product = get_object_or_404(Product, pk=product_id)
    product.is_active = not product.is_active
    product.save(update_fields=['is_active'])
    state = 'visible in store' if product.is_active else 'hidden from store'
    messages.success(request, f'{product.name} is now {state}.')
    return _admin_redirect(request)


@role_required([User.Role.ADMIN], login_url='admin_login')
@require_POST
def admin_update_order_status(request, order_id):
    order = get_object_or_404(Order, pk=order_id)
    new_status = request.POST.get('status', '').strip()
    if new_status not in dict(Order.Status.choices):
        messages.error(request, 'Invalid order status.')
        return _admin_redirect(request)
    order.status = new_status
    order.save(update_fields=['status'])
    messages.success(request, f'Order {order.order_number} marked as {order.get_status_display()}.')
    return _admin_redirect(request)
