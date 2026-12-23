from decimal import Decimal

from django.test import Client, TestCase
from django.urls import reverse

from pets.models import Pet

from .models import DoctorProfile, OwnerProfile, User


class AccountsAuthTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.admin = User.objects.create_superuser(
            username='admin1',
            email='admin1@petpal.local',
            password='StrongPassword!123',
        )

    def test_landing_page_loads(self):
        res = self.client.get(reverse('home'), HTTP_HOST='127.0.0.1')
        self.assertEqual(res.status_code, 200)
        self.assertContains(res, 'Sign in')

    def test_owner_register_without_username_and_with_pet(self):
        res = self.client.post(
            reverse('register_owner'),
            {
                'full_name': 'Maya Nair',
                'email': 'maya@example.com',
                'phone': '9876543210',
                'street': 'Flat 4B, MG Road',
                'city': 'Kochi',
                'state': 'Kerala',
                'zip_code': '682016',
                'pet_name': 'Snowy',
                'pet_species': 'dog',
                'pet_breed': '',
                'password1': 'SafePetPass!2026',
                'password2': 'SafePetPass!2026',
            },
            HTTP_HOST='127.0.0.1',
            follow=True,
        )
        self.assertEqual(res.status_code, 200)
        self.assertContains(res, 'Owner Dashboard')
        self.assertContains(res, 'Snowy')
        self.assertContains(res, 'Breed AI soon')

        profile = OwnerProfile.objects.get(user__email='maya@example.com')
        self.assertEqual(profile.user.username, 'maya')
        self.assertEqual(profile.address, 'Flat 4B, MG Road, Kochi, Kerala - 682016')
        self.assertTrue(Pet.objects.filter(owner=profile, name='Snowy', breed='').exists())

        out = self.client.post(reverse('logout'), HTTP_HOST='127.0.0.1')
        self.assertEqual(out.status_code, 302)

        login_res = self.client.post(
            reverse('login'),
            {'identifier': 'maya@example.com', 'password': 'SafePetPass!2026'},
            HTTP_HOST='127.0.0.1',
        )
        self.assertRedirects(login_res, reverse('owner_dashboard'), fetch_redirect_response=False)

        forbidden = self.client.get(reverse('admin_dashboard'), HTTP_HOST='127.0.0.1')
        self.assertEqual(forbidden.status_code, 403)

    def test_doctor_pending_without_username_then_admin_approves(self):
        res = self.client.post(
            reverse('register_doctor'),
            {
                'full_name': 'Dr. Arun Menon',
                'email': 'arun@clinic.local',
                'specialization': 'Canine & Feline Care',
                'phone': '9998887776',
                'consultation_fee': '600.00',
                'password1': 'SafeVetPass!2026',
                'password2': 'SafeVetPass!2026',
            },
            HTTP_HOST='127.0.0.1',
        )
        self.assertRedirects(res, reverse('pending_approval'), fetch_redirect_response=False)

        doctor_profile = DoctorProfile.objects.get(user__email='arun@clinic.local')
        self.assertEqual(doctor_profile.user.username, 'arun')
        self.assertFalse(doctor_profile.is_approved)
        self.assertEqual(doctor_profile.consultation_fee, Decimal('600.00'))

        blocked = self.client.get(reverse('doctor_dashboard'), HTTP_HOST='127.0.0.1')
        self.assertRedirects(blocked, reverse('pending_approval'), fetch_redirect_response=False)

        self.client.force_login(self.admin)
        approve = self.client.post(
            reverse('toggle_doctor_approval', args=[doctor_profile.pk]),
            HTTP_HOST='127.0.0.1',
        )
        self.assertRedirects(approve, reverse('admin_dashboard'), fetch_redirect_response=False)

        doctor_profile.refresh_from_db()
        self.assertTrue(doctor_profile.is_approved)
        self.assertTrue(doctor_profile.user.is_approved)

        self.client.force_login(doctor_profile.user)
        ok = self.client.get(reverse('doctor_dashboard'), HTTP_HOST='127.0.0.1')
        self.assertEqual(ok.status_code, 200)
        self.assertContains(ok, 'Doctor Dashboard')

        # Approved doctor is still blocked from /admin/
        doc_admin_block = self.client.get('/admin/', HTTP_HOST='127.0.0.1')
        self.assertEqual(doc_admin_block.status_code, 403)

    def test_manual_admin_panel_route_and_access_control(self):
        # Anonymous visit to /admin/ goes to /admin/login/
        anon = self.client.get('/admin/', HTTP_HOST='127.0.0.1')
        self.assertRedirects(anon, '/admin/login/?next=/admin/', fetch_redirect_response=False)

        # Owner cannot sign in via /admin/login/
        owner_user = User.objects.create_user(
            username='sam',
            email='sam@example.com',
            password='SafeOwnerPass!2026',
            role=User.Role.OWNER,
            is_approved=True,
        )
        rejected = self.client.post(
            reverse('admin_login'),
            {'identifier': 'sam@example.com', 'password': 'SafeOwnerPass!2026'},
            HTTP_HOST='127.0.0.1',
        )
        self.assertEqual(rejected.status_code, 200)
        self.assertContains(rejected, 'Administrator credentials required.')

        # Admin signs in at /admin/login/ and reaches /admin/
        ok = self.client.post(
            reverse('admin_login'),
            {'identifier': 'admin1@petpal.local', 'password': 'StrongPassword!123'},
            HTTP_HOST='127.0.0.1',
            follow=True,
        )
        self.assertEqual(ok.status_code, 200)
        self.assertContains(ok, 'Admin Dashboard')
        self.assertContains(ok, 'Most Registered Breeds')
        self.assertContains(ok, 'Most Registered Locations')

    def test_admin_analytics_and_tabs_render_breed_and_location_stats(self):
        owner = OwnerProfile.objects.create(
            user=User.objects.create_user(
                username='tina',
                email='tina@example.com',
                password='SafeOwnerPass!2026',
                role=User.Role.OWNER,
                is_approved=True,
            ),
            full_name='Tina Jose',
            address='MG Road, Kochi, Kerala - 682016',
        )
        Pet.objects.create(owner=owner, name='Puff', species=Pet.Species.DOG, breed='Toy Poodle')
        Pet.objects.create(owner=owner, name='Luna', species=Pet.Species.CAT, breed='')

        self.client.force_login(self.admin)
        overview = self.client.get(reverse('admin_dashboard'), HTTP_HOST='127.0.0.1')
        self.assertEqual(overview.status_code, 200)
        self.assertContains(overview, 'Toy Poodle')
        self.assertContains(overview, 'Kochi, Kerala')
        self.assertContains(overview, 'donut-data-breeds')
        self.assertContains(overview, 'donut-data-locations')
        self.assertContains(overview, 'donut-data-categories')

        # Clicking a slice filters the Users & Pets tab
        loc_filtered = self.client.get(
            reverse('admin_dashboard'),
            {'tab': 'users', 'location': 'Kochi, Kerala'},
            HTTP_HOST='127.0.0.1',
        )
        self.assertEqual(loc_filtered.status_code, 200)
        self.assertContains(loc_filtered, 'Tina Jose')

        breed_filtered = self.client.get(
            reverse('admin_dashboard'),
            {'tab': 'users', 'breed': 'Toy Poodle'},
            HTTP_HOST='127.0.0.1',
        )
        self.assertEqual(breed_filtered.status_code, 200)
        self.assertContains(breed_filtered, 'Puff')
        self.assertNotContains(breed_filtered, 'Luna')

        for tab in ('doctors', 'store', 'orders', 'users'):
            res = self.client.get(reverse('admin_dashboard'), {'tab': tab}, HTTP_HOST='127.0.0.1')
            self.assertEqual(res.status_code, 200)
