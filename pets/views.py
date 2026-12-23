from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from accounts.models import OwnerProfile, User
from accounts.views import role_required

from .forms import PetForm
from .models import Pet


def _get_owner(user):
    profile, _ = OwnerProfile.objects.get_or_create(
        user=user,
        defaults={'full_name': user.username},
    )
    return profile


@role_required([User.Role.OWNER])
def pet_list(request):
    owner = _get_owner(request.user)
    pets = owner.pets.all()
    return render(request, 'pets/pet_list.html', {'pets': pets})


@role_required([User.Role.OWNER])
def pet_create(request):
    owner = _get_owner(request.user)
    form = PetForm(request.POST or None, request.FILES or None)
    if request.method == 'POST' and form.is_valid():
        pet = form.save(commit=False)
        pet.owner = owner
        pet.save()
        messages.success(request, f'{pet.name} has been added to your pets.')
        return redirect('pet_list')
    return render(request, 'pets/pet_form.html', {'form': form, 'is_edit': False})


@role_required([User.Role.OWNER])
def pet_edit(request, pet_id):
    owner = _get_owner(request.user)
    pet = get_object_or_404(Pet, pk=pet_id, owner=owner)
    form = PetForm(request.POST or None, request.FILES or None, instance=pet)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, f'Updated {pet.name}.')
        return redirect('pet_list')
    return render(request, 'pets/pet_form.html', {'form': form, 'pet': pet, 'is_edit': True})


@role_required([User.Role.OWNER])
@require_POST
def pet_delete(request, pet_id):
    owner = _get_owner(request.user)
    pet = get_object_or_404(Pet, pk=pet_id, owner=owner)
    name = pet.name
    pet.delete()
    messages.info(request, f'Removed {name} from your pets.')
    return redirect('pet_list')
