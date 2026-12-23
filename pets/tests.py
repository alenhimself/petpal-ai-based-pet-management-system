from decimal import Decimal

from django.test import Client, TestCase
from django.urls import reverse

from accounts.models import OwnerProfile, User

from .models import Pet


class PetsWorkflowTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.owner_user = User.objects.create_user(
            username='noah',
            email='noah@example.com',
            password='SafeOwnerPass!2026',
            role=User.Role.OWNER,
            is_approved=True,
        )
        self.owner = OwnerProfile.objects.create(user=self.owner_user, full_name='Noah Thomas')

    def test_owner_can_add_edit_delete_pet_without_breed(self):
        self.client.force_login(self.owner_user)
        res = self.client.post(
            reverse('pet_create'),
            {
                'name': 'Milo',
                'species': 'dog',
                'breed': '',
                'gender': 'male',
                'weight_kg': '5.4',
            },
            HTTP_HOST='127.0.0.1',
            follow=True,
        )
        self.assertEqual(res.status_code, 200)
        self.assertContains(res, 'Milo')
        self.assertContains(res, 'AI Breed Detector Coming Soon')

        pet = Pet.objects.get(owner=self.owner, name='Milo')
        self.assertEqual(pet.weight_kg, Decimal('5.40'))

        edit_res = self.client.post(
            reverse('pet_edit', args=[pet.pk]),
            {
                'name': 'Milo',
                'species': 'dog',
                'breed': 'Toy Poodle',
                'gender': 'male',
                'weight_kg': '5.6',
            },
            HTTP_HOST='127.0.0.1',
            follow=True,
        )
        self.assertEqual(edit_res.status_code, 200)
        pet.refresh_from_db()
        self.assertEqual(pet.breed, 'Toy Poodle')

        del_res = self.client.post(reverse('pet_delete', args=[pet.pk]), HTTP_HOST='127.0.0.1')
        self.assertRedirects(del_res, reverse('pet_list'), fetch_redirect_response=False)
        self.assertFalse(Pet.objects.filter(pk=pet.pk).exists())
