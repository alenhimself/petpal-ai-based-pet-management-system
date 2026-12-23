from decimal import Decimal
from django.db import migrations


INITIAL_PRODUCTS = [
    {
        'name': 'Pedigree Adult Dry Dog Food (Chicken & Vegetables)',
        'brand': 'Pedigree',
        'category': 'food',
        'pet_type': 'dog',
        'pack_size': '1.2 kg',
        'price': Decimal('250.00'),
        'stock_qty': 28,
        'description': 'Complete everyday nutrition for adult dogs with protein, zinc, and omega fatty acids.',
    },
    {
        'name': 'Pedigree Puppy Dry Food (Chicken & Milk)',
        'brand': 'Pedigree',
        'category': 'food',
        'pet_type': 'dog',
        'pack_size': '3 kg',
        'price': Decimal('720.00'),
        'stock_qty': 18,
        'description': 'Balanced DHA and calcium blend supporting puppy bone growth and immunity.',
    },
    {
        'name': 'Drools Chicken & Egg Adult Dog Food',
        'brand': 'Drools',
        'category': 'food',
        'pet_type': 'dog',
        'pack_size': '3 kg',
        'price': Decimal('649.00'),
        'stock_qty': 24,
        'description': 'High-digestibility real chicken and egg formula for active adult dogs.',
    },
    {
        'name': 'Royal Canin Mini Puppy Dry Dog Food',
        'brand': 'Royal Canin',
        'category': 'food',
        'pet_type': 'dog',
        'pack_size': '1 kg',
        'price': Decimal('1050.00'),
        'stock_qty': 12,
        'description': 'Breed-tailored kibble designed for small-breed puppies up to 10 months.',
    },
    {
        'name': 'Royal Canin Maxi Adult Dog Food',
        'brand': 'Royal Canin',
        'category': 'food',
        'pet_type': 'dog',
        'pack_size': '3 kg',
        'price': Decimal('2650.00'),
        'stock_qty': 9,
        'description': 'Digestive and joint support nutrition formulated for large-breed adult dogs.',
    },
    {
        'name': 'Whiskas Adult Dry Cat Food (Ocean Fish)',
        'brand': 'Whiskas',
        'category': 'food',
        'pet_type': 'cat',
        'pack_size': '1.2 kg',
        'price': Decimal('435.00'),
        'stock_qty': 22,
        'description': 'Crunchy fish-flavored pockets enriched with vitamin A and taurine for healthy eyes and coat.',
    },
    {
        'name': 'Whiskas Tuna in Jelly Wet Cat Food (Pack of 12)',
        'brand': 'Whiskas',
        'category': 'food',
        'pet_type': 'cat',
        'pack_size': '12 x 80 g',
        'price': Decimal('680.00'),
        'stock_qty': 16,
        'description': 'Hydrating wet meal pouches made with real tuna chunks in savory jelly.',
    },
    {
        'name': 'Me-O Creamy Cat Treats (Salmon & Tuna)',
        'brand': 'Me-O',
        'category': 'treats',
        'pet_type': 'cat',
        'pack_size': '4 x 15 g',
        'price': Decimal('95.00'),
        'stock_qty': 40,
        'description': 'Lickable creamy reward tubes fortified with taurine and omega-6.',
    },
    {
        'name': 'Drools Calcium Milk Bone Dog Treats',
        'brand': 'Drools',
        'category': 'treats',
        'pet_type': 'dog',
        'pack_size': '400 g',
        'price': Decimal('185.00'),
        'stock_qty': 30,
        'description': 'Crunchy bone-shaped chews that help reduce tartar buildup during training.',
    },
    {
        'name': 'Himalaya Erina-EP Tick & Flea Pet Shampoo',
        'brand': 'Himalaya',
        'category': 'grooming',
        'pet_type': 'all',
        'pack_size': '200 ml',
        'price': Decimal('240.00'),
        'stock_qty': 20,
        'description': 'Herbal neem and eucalyptus cleanser that gently protects coats from ticks and fleas.',
    },
    {
        'name': 'Braided Cotton Chew Rope & Rubber Ball Set',
        'brand': 'Petpal Care',
        'category': 'toys',
        'pet_type': 'all',
        'pack_size': '2 pcs',
        'price': Decimal('299.00'),
        'stock_qty': 15,
        'description': 'Durable fetch ball and cotton dental rope for daily indoor and outdoor play.',
    },
    {
        'name': 'Daily Multivitamin & Coat Chews (60 Tablets)',
        'brand': 'Petpal Care',
        'category': 'care',
        'pet_type': 'all',
        'pack_size': '60 tabs',
        'price': Decimal('349.00'),
        'stock_qty': 14,
        'description': 'Vet-formulated omega, biotin, and zinc supplement for skin and immunity support.',
    },
]


def seed_products(apps, schema_editor):
    Product = apps.get_model('store', 'Product')
    for item in INITIAL_PRODUCTS:
        Product.objects.get_or_create(
            name=item['name'],
            pack_size=item['pack_size'],
            defaults=item,
        )


def unseed_products(apps, schema_editor):
    Product = apps.get_model('store', 'Product')
    names = [item['name'] for item in INITIAL_PRODUCTS]
    Product.objects.filter(name__in=names).delete()


class Migration(migrations.Migration):
    dependencies = [
        ('store', '0001_initial'),
    ]

    operations = [
        migrations.RunPython(seed_products, unseed_products),
    ]
