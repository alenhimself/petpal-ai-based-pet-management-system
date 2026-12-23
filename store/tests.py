from decimal import Decimal

from django.test import Client, TestCase
from django.urls import reverse

from accounts.models import OwnerProfile, User

from .models import CartItem, Order, Product, Transaction


class StoreWorkflowTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.admin = User.objects.create_superuser(
            username='storeadmin',
            email='storeadmin@petpal.local',
            password='StrongPassword!123',
        )
        self.owner_user = User.objects.create_user(
            username='ria',
            email='ria@example.com',
            password='SafeOwnerPass!2026',
            role=User.Role.OWNER,
            is_approved=True,
        )
        self.owner = OwnerProfile.objects.create(
            user=self.owner_user,
            full_name='Ria Mathew',
            phone='9876543210',
            address='MG Road, Kochi',
        )

    def test_store_catalog_seeded_with_images_and_accessories(self):
        res = self.client.get(reverse('store_catalog'), HTTP_HOST='127.0.0.1')
        self.assertEqual(res.status_code, 200)
        self.assertContains(res, 'Pedigree Adult Dry Dog Food')
        self.assertContains(res, 'Woven Nylon Dog Collar')
        self.assertContains(res, 'Add to Cart')
        self.assertNotContains(res, 'Sign in to buy')

        collar = Product.objects.get(name__startswith='Woven Nylon Dog Collar')
        self.assertIn('dog-collar-leash.jpg', collar.display_image_url)

        cat_res = self.client.get(reverse('store_catalog'), {'pet': 'cat'}, HTTP_HOST='127.0.0.1')
        self.assertEqual(cat_res.status_code, 200)
        self.assertContains(cat_res, 'Whiskas Adult Dry Cat Food')
        self.assertNotContains(cat_res, 'Pedigree Adult Dry Dog Food')

    def test_guest_add_to_cart_forces_login_then_adds_item(self):
        collar = Product.objects.get(name__startswith='Woven Nylon Dog Collar')
        res = self.client.post(
            reverse('store_add_to_cart', args=[collar.pk]),
            HTTP_HOST='127.0.0.1',
        )
        self.assertRedirects(
            res,
            f"{reverse('login')}?next={reverse('store_cart')}",
            fetch_redirect_response=False,
        )

        # Logging in automatically adds the pending item and lands on cart
        login_res = self.client.post(
            reverse('login'),
            {'identifier': 'ria@example.com', 'password': 'SafeOwnerPass!2026'},
            HTTP_HOST='127.0.0.1',
            follow=True,
        )
        self.assertEqual(login_res.status_code, 200)
        self.assertTrue(CartItem.objects.filter(owner=self.owner, product=collar, quantity=1).exists())
        self.assertContains(login_res, 'Woven Nylon Dog Collar')

    def test_owner_cart_and_atomic_checkout(self):
        product = Product.objects.get(name__startswith='Me-O Creamy Cat Treats')
        initial_stock = product.stock_qty

        self.client.force_login(self.owner_user)
        add_res = self.client.post(
            reverse('store_add_to_cart', args=[product.pk]),
            HTTP_HOST='127.0.0.1',
        )
        self.assertRedirects(add_res, reverse('store_catalog'), fetch_redirect_response=False)

        cart_item = CartItem.objects.get(owner=self.owner, product=product)
        self.client.post(
            reverse('store_update_cart_item', args=[cart_item.pk]),
            {'action': 'inc'},
            HTTP_HOST='127.0.0.1',
        )
        cart_item.refresh_from_db()
        self.assertEqual(cart_item.quantity, 2)

        checkout_res = self.client.post(
            reverse('store_checkout'),
            {'shipping_address': 'MG Road, Kochi 682016'},
            HTTP_HOST='127.0.0.1',
            follow=True,
        )
        self.assertEqual(checkout_res.status_code, 200)

        product.refresh_from_db()
        self.assertEqual(product.stock_qty, initial_stock - 2)
        self.assertFalse(CartItem.objects.filter(owner=self.owner).exists())

        order = Order.objects.get(owner=self.owner)
        self.assertEqual(order.total_amount, product.price * 2)
        self.assertTrue(Transaction.objects.filter(order=order, status=Transaction.Status.PAID).exists())
        self.assertContains(checkout_res, order.order_number)
        self.assertContains(checkout_res, order.transaction.receipt_no)

    def test_checkout_blocks_insufficient_stock_atomically(self):
        product = Product.objects.create(
            name='Limited Edition Collar',
            brand='Petpal',
            category=Product.Category.ACCESSORIES,
            pet_type=Product.PetType.ALL,
            price=Decimal('499.00'),
            stock_qty=1,
        )
        CartItem.objects.create(owner=self.owner, product=product, quantity=3)

        self.client.force_login(self.owner_user)
        res = self.client.post(
            reverse('store_checkout'),
            {'shipping_address': 'Kochi'},
            HTTP_HOST='127.0.0.1',
        )
        self.assertRedirects(res, reverse('store_cart'), fetch_redirect_response=False)

        product.refresh_from_db()
        self.assertEqual(product.stock_qty, 1)
        self.assertFalse(Order.objects.filter(owner=self.owner).exists())

    def test_admin_can_add_update_toggle_product_and_order_status(self):
        self.client.force_login(self.owner_user)
        forbidden = self.client.post(reverse('admin_add_product'), {}, HTTP_HOST='127.0.0.1')
        self.assertEqual(forbidden.status_code, 403)

        self.client.force_login(self.admin)
        add_res = self.client.post(
            reverse('admin_add_product'),
            {
                'name': 'Steel Double Pet Bowl',
                'brand': 'Petpal',
                'category': 'accessories',
                'pet_type': 'all',
                'pack_size': '2 x 500 ml',
                'price': '399.00',
                'stock_qty': '10',
                'description': 'Anti-skid stainless steel bowls.',
                'is_active': 'on',
            },
            HTTP_HOST='127.0.0.1',
        )
        self.assertRedirects(add_res, reverse('admin_dashboard'), fetch_redirect_response=False)
        product = Product.objects.get(name='Steel Double Pet Bowl')

        self.client.post(
            reverse('admin_update_product', args=[product.pk]),
            {'price': '349.00', 'stock_qty': '15'},
            HTTP_HOST='127.0.0.1',
        )
        product.refresh_from_db()
        self.assertEqual(product.price, Decimal('349.00'))
        self.assertEqual(product.stock_qty, 15)

        self.client.post(reverse('admin_toggle_product', args=[product.pk]), HTTP_HOST='127.0.0.1')
        product.refresh_from_db()
        self.assertFalse(product.is_active)

        order = Order.objects.create(owner=self.owner, total_amount=Decimal('349.00'))
        self.client.post(
            reverse('admin_update_order_status', args=[order.pk]),
            {'status': Order.Status.PACKED},
            HTTP_HOST='127.0.0.1',
        )
        order.refresh_from_db()
        self.assertEqual(order.status, Order.Status.PACKED)
