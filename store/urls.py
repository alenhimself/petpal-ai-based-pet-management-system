from django.urls import path

from . import views

urlpatterns = [
    path('store/', views.store_catalog, name='store_catalog'),
    path('store/cart/', views.cart_view, name='store_cart'),
    path('store/cart/add/<int:product_id>/', views.add_to_cart, name='store_add_to_cart'),
    path('store/cart/update/<int:item_id>/', views.update_cart_item, name='store_update_cart_item'),
    path('store/checkout/', views.checkout_view, name='store_checkout'),
    path('store/orders/', views.order_list, name='store_orders'),
    path('store/orders/<str:order_number>/', views.order_detail, name='store_order_detail'),
    path('dashboard/admin/products/add/', views.admin_add_product, name='admin_add_product'),
    path('dashboard/admin/products/<int:product_id>/update/', views.admin_update_product, name='admin_update_product'),
    path('dashboard/admin/products/<int:product_id>/toggle/', views.admin_toggle_product, name='admin_toggle_product'),
    path('dashboard/admin/orders/<int:order_id>/status/', views.admin_update_order_status, name='admin_update_order_status'),
]
