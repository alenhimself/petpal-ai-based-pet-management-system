from decimal import Decimal
import uuid

from django.db import models
from django.templatetags.static import static

from accounts.models import OwnerProfile


class Product(models.Model):
    class Category(models.TextChoices):
        FOOD = 'food', 'Pet Food'
        TREATS = 'treats', 'Treats & Chews'
        ACCESSORIES = 'accessories', 'Collars & Accessories'
        TOYS = 'toys', 'Toys'
        GROOMING = 'grooming', 'Grooming'
        CARE = 'care', 'Health & Care'

    class PetType(models.TextChoices):
        DOG = 'dog', 'Dogs'
        CAT = 'cat', 'Cats'
        ALL = 'all', 'Dogs & Cats'

    name = models.CharField(max_length=160)
    brand = models.CharField(max_length=80, blank=True)
    category = models.CharField(
        max_length=20,
        choices=Category.choices,
        default=Category.FOOD,
    )
    pet_type = models.CharField(
        max_length=10,
        choices=PetType.choices,
        default=PetType.ALL,
    )
    pack_size = models.CharField(max_length=40, blank=True, help_text='e.g. 1.2 kg, 200 ml')
    description = models.TextField(blank=True)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    stock_qty = models.PositiveIntegerField(default=0)
    image = models.ImageField(upload_to='products/', blank=True, null=True)
    static_image = models.CharField(max_length=255, blank=True, help_text='Relative path under static/, e.g. img/products/dog-food.png')
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['category', 'name']

    def __str__(self):
        return f'{self.name} ({self.pack_size})' if self.pack_size else self.name

    @property
    def in_stock(self):
        return self.stock_qty > 0

    @property
    def display_image_url(self):
        if self.image:
            return self.image.url
        if self.static_image:
            return static(self.static_image)
        return ''


class CartItem(models.Model):
    owner = models.ForeignKey(
        OwnerProfile,
        on_delete=models.CASCADE,
        related_name='cart_items',
    )
    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name='in_carts',
    )
    quantity = models.PositiveIntegerField(default=1)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['owner', 'product'], name='unique_owner_product_cart'),
        ]

    def __str__(self):
        return f'{self.owner} — {self.product.name} x{self.quantity}'

    @property
    def subtotal(self):
        return (self.product.price * self.quantity).quantize(Decimal('0.01'))


class Order(models.Model):
    class Status(models.TextChoices):
        PLACED = 'placed', 'Placed'
        PACKED = 'packed', 'Packed'
        DELIVERED = 'delivered', 'Delivered'
        CANCELLED = 'cancelled', 'Cancelled'

    owner = models.ForeignKey(
        OwnerProfile,
        on_delete=models.CASCADE,
        related_name='orders',
    )
    order_number = models.CharField(max_length=32, unique=True, editable=False)
    total_amount = models.DecimalField(max_digits=10, decimal_places=2)
    status = models.CharField(
        max_length=16,
        choices=Status.choices,
        default=Status.PLACED,
    )
    shipping_address = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def save(self, *args, **kwargs):
        if not self.order_number:
            self.order_number = f'PP-{uuid.uuid4().hex[:8].upper()}'
        super().save(*args, **kwargs)

    def __str__(self):
        return self.order_number


class OrderItem(models.Model):
    order = models.ForeignKey(
        Order,
        on_delete=models.CASCADE,
        related_name='items',
    )
    product = models.ForeignKey(
        Product,
        on_delete=models.PROTECT,
        related_name='order_items',
    )
    quantity = models.PositiveIntegerField()
    unit_price = models.DecimalField(max_digits=10, decimal_places=2)

    @property
    def line_total(self):
        return (self.unit_price * self.quantity).quantize(Decimal('0.01'))

    def __str__(self):
        return f'{self.order.order_number}: {self.product.name} x{self.quantity}'


class Transaction(models.Model):
    class RefType(models.TextChoices):
        ORDER = 'order', 'Store Order'
        APPOINTMENT = 'appointment', 'Vet Appointment'

    class Status(models.TextChoices):
        PAID = 'paid', 'Paid'
        PENDING = 'pending', 'Pending'
        REFUNDED = 'refunded', 'Refunded'

    owner = models.ForeignKey(
        OwnerProfile,
        on_delete=models.CASCADE,
        related_name='transactions',
    )
    ref_type = models.CharField(
        max_length=16,
        choices=RefType.choices,
        default=RefType.ORDER,
    )
    order = models.OneToOneField(
        Order,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='transaction',
    )
    appointment = models.OneToOneField(
        'bookings.Appointment',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='transaction',
    )
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    status = models.CharField(
        max_length=16,
        choices=Status.choices,
        default=Status.PAID,
    )
    receipt_no = models.CharField(max_length=32, unique=True, editable=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def save(self, *args, **kwargs):
        if not self.receipt_no:
            self.receipt_no = f'RCPT-{uuid.uuid4().hex[:8].upper()}'
        super().save(*args, **kwargs)

    def __str__(self):
        return f'{self.receipt_no} — ₹{self.amount}'
