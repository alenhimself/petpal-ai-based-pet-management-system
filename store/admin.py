from django.contrib import admin

from .models import CartItem, Order, OrderItem, Product, Transaction


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ('name', 'brand', 'category', 'pet_type', 'pack_size', 'price', 'stock_qty', 'is_active')
    list_filter = ('category', 'pet_type', 'is_active')
    search_fields = ('name', 'brand', 'description')


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    readonly_fields = ('product', 'quantity', 'unit_price')


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ('order_number', 'owner', 'total_amount', 'status', 'created_at')
    list_filter = ('status',)
    search_fields = ('order_number', 'owner__full_name')
    inlines = [OrderItemInline]


@admin.register(Transaction)
class TransactionAdmin(admin.ModelAdmin):
    list_display = ('receipt_no', 'owner', 'ref_type', 'amount', 'status', 'created_at')
    list_filter = ('ref_type', 'status')
    search_fields = ('receipt_no', 'owner__full_name')


admin.site.register(CartItem)
