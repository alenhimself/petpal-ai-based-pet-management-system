from decimal import Decimal
from django.db import migrations


IMAGE_UPDATES = {
    'Pedigree Adult Dry Dog Food (Chicken & Vegetables)': 'img/products/dog-food-classic.jpg',
    'Pedigree Puppy Dry Food (Chicken & Milk)': 'img/products/dog-food-classic.jpg',
    'Drools Chicken & Egg Adult Dog Food': 'img/products/dog-food-classic.jpg',
    'Royal Canin Mini Puppy Dry Dog Food': 'img/products/dog-food-premium.jpg',
    'Royal Canin Maxi Adult Dog Food': 'img/products/dog-food-premium.jpg',
    'Whiskas Adult Dry Cat Food (Ocean Fish)': 'img/products/cat-food.jpg',
    'Whiskas Tuna in Jelly Wet Cat Food (Pack of 12)': 'img/products/cat-food.jpg',
    'Me-O Creamy Cat Treats (Salmon & Tuna)': 'img/products/pet-treats.jpg',
    'Drools Calcium Milk Bone Dog Treats': 'img/products/pet-treats.jpg',
    'Himalaya Erina-EP Tick & Flea Pet Shampoo': 'img/products/pet-grooming.jpg',
    'Braided Cotton Chew Rope & Rubber Ball Set': 'img/products/chew-rope-ball.jpg',
    'Daily Multivitamin & Coat Chews (60 Tablets)': 'img/products/pet-supplements.jpg',
}

ACCESSORY_PRODUCTS = [
    {
        'name': 'Woven Nylon Dog Collar & Matching Leash Set',
        'brand': 'Petpal Gear',
        'category': 'accessories',
        'pet_type': 'dog',
        'pack_size': 'Medium · 1.5 m',
        'price': Decimal('450.00'),
        'stock_qty': 20,
        'static_image': 'img/products/dog-collar-leash.jpg',
        'description': 'Heavy-duty woven nylon collar with brushed metal clasp and padded everyday walking leash.',
    },
    {
        'name': 'Stainless Steel Double Pet Feeding Bowl Set',
        'brand': 'Petpal Home',
        'category': 'accessories',
        'pet_type': 'all',
        'pack_size': '2 x 450 ml',
        'price': Decimal('520.00'),
        'stock_qty': 18,
        'static_image': 'img/products/pet-feeding-bowls.jpg',
        'description': 'Removable food-grade steel bowls resting on a non-slip washable silicone feeding mat.',
    },
]


def apply_images_and_accessories(apps, schema_editor):
    Product = apps.get_model('store', 'Product')
    for name, img_path in IMAGE_UPDATES.items():
        Product.objects.filter(name=name).update(static_image=img_path)

    for item in ACCESSORY_PRODUCTS:
        Product.objects.get_or_create(
            name=item['name'],
            pack_size=item['pack_size'],
            defaults=item,
        )


def revert_images_and_accessories(apps, schema_editor):
    Product = apps.get_model('store', 'Product')
    Product.objects.filter(name__in=[i['name'] for i in ACCESSORY_PRODUCTS]).delete()
    Product.objects.filter(name__in=list(IMAGE_UPDATES.keys())).update(static_image='')


class Migration(migrations.Migration):
    dependencies = [
        ('store', '0003_product_static_image_alter_product_category'),
    ]

    operations = [
        migrations.RunPython(apply_images_and_accessories, revert_images_and_accessories),
    ]
