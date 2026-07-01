"""
Management command: seed_products

Creates realistic test data for manual API testing:
  - 3 roles  (Admin, Manager, Staff)
  - 3 users  (one per role)
  - 5 categories  (2 root + 3 children)
  - 5 products    (InventoryRecord auto-created by signal)
  - Adjusts stock to realistic levels (one product intentionally low)

Usage:
    python manage.py seed_products
    python manage.py seed_products --clear   # wipe and re-seed
"""

from django.core.management.base import BaseCommand
from django.db import transaction


# ---------------------------------------------------------------------------
# Seed data definitions
# ---------------------------------------------------------------------------

ROLES = [
    {"name": "Admin",   "description": "Full system access."},
    {"name": "Manager", "description": "Product and inventory management."},
    {"name": "Staff",   "description": "Read-only access to products and stock."},
]

USERS = [
    {
        "email": "admin@inventory.dev",
        "password": "Admin@1234",
        "first_name": "Alice",
        "last_name": "Admin",
        "role_name": "Admin",
        "is_staff": True,
    },
    {
        "email": "manager@inventory.dev",
        "password": "Manager@1234",
        "first_name": "Bob",
        "last_name": "Manager",
        "role_name": "Manager",
        "is_staff": False,
    },
    {
        "email": "staff@inventory.dev",
        "password": "Staff@1234",
        "first_name": "Carol",
        "last_name": "Staff",
        "role_name": "Staff",
        "is_staff": False,
    },
]

# (name, slug, description, parent_slug or None)
CATEGORIES = [
    (
        "Electronics",
        "electronics",
        "Consumer electronics and accessories.",
        None,
    ),
    (
        "Home Appliances",
        "home-appliances",
        "Appliances for kitchen and home use.",
        None,
    ),
    (
        "Smartphones",
        "smartphones",
        "Mobile phones and accessories.",
        "electronics",
    ),
    (
        "Laptops",
        "laptops",
        "Portable computers.",
        "electronics",
    ),
    (
        "Kitchen Gadgets",
        "kitchen-gadgets",
        "Small tools and gadgets for the kitchen.",
        "home-appliances",
    ),
]

# (name, sku, description, category_slug, unit_price, cost_price, uom, qty, threshold)
PRODUCTS = [
    (
        "iPhone 15 Pro",
        "PHONE-APPLE-001",
        "Apple iPhone 15 Pro 256 GB – Natural Titanium.",
        "smartphones",
        "999.99",
        "720.00",
        "pcs",
        50,
        10,
    ),
    (
        "Samsung Galaxy S24",
        "PHONE-SAMSUNG-001",
        "Samsung Galaxy S24 128 GB – Phantom Black.",
        "smartphones",
        "849.99",
        "600.00",
        "pcs",
        35,
        10,
    ),
    (
        "MacBook Air M2",
        "LAPTOP-APPLE-001",
        'Apple MacBook Air 13" M2 chip, 8 GB RAM, 256 GB SSD.',
        "laptops",
        "1099.00",
        "800.00",
        "pcs",
        20,
        5,
    ),
    (
        "Dell XPS 15",
        "LAPTOP-DELL-001",
        'Dell XPS 15 9530, Intel Core i7, 16 GB RAM, 512 GB SSD.',
        "laptops",
        "1299.00",
        "950.00",
        "pcs",
        12,
        5,
    ),
    (
        "Bluetooth Wireless Mouse",
        "ACC-MOUSE-BT-001",
        "Ergonomic Bluetooth mouse, 1600 DPI, compatible with all OS.",
        "electronics",
        "49.99",
        "22.00",
        "pcs",
        # Intentionally low stock to demonstrate the low-stock endpoint.
        7,
        15,
    ),
]


class Command(BaseCommand):
    help = "Seed the database with 5 sample categories and 5 sample products for testing."

    def add_arguments(self, parser):
        parser.add_argument(
            "--clear",
            action="store_true",
            help="Remove all existing seed data before re-seeding.",
        )

    def handle(self, *args, **options):
        if options["clear"]:
            self._clear()

        with transaction.atomic():
            roles = self._seed_roles()
            self._seed_users(roles)
            categories = self._seed_categories()
            self._seed_products(categories)

        self.stdout.write(self.style.SUCCESS("\nSeeding complete."))
        self._print_credentials()

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _clear(self):
        from products.models.product import Product
        from products.models.category import Category
        from accounts.models.user import User
        from accounts.models.role import Role

        self.stdout.write("Clearing existing seed data …")
        Product.objects.filter(sku__in=[p[1] for p in PRODUCTS]).delete()
        Category.objects.filter(slug__in=[c[1] for c in CATEGORIES]).delete()
        User.objects.filter(email__in=[u["email"] for u in USERS]).delete()
        Role.objects.filter(name__in=[r["name"] for r in ROLES]).delete()

    def _seed_roles(self):
        from accounts.models.role import Role

        self.stdout.write("Seeding roles …")
        roles = {}
        for data in ROLES:
            role, created = Role.objects.get_or_create(
                name=data["name"],
                defaults={"description": data["description"]},
            )
            roles[role.name] = role
            status = "created" if created else "exists"
            self.stdout.write(f"  Role '{role.name}' — {status}")
        return roles

    def _seed_users(self, roles):
        from accounts.models.user import User

        self.stdout.write("Seeding users …")
        for data in USERS:
            if User.objects.filter(email=data["email"]).exists():
                self.stdout.write(f"  User '{data['email']}' — exists")
                continue

            user = User.objects.create_user(
                email=data["email"],
                password=data["password"],
                first_name=data["first_name"],
                last_name=data["last_name"],
                role=roles.get(data["role_name"]),
                is_staff=data["is_staff"],
            )
            self.stdout.write(f"  User '{user.email}' — created")

    def _seed_categories(self):
        from products.models.category import Category

        self.stdout.write("Seeding categories …")
        created_map = {}

        for name, slug, description, parent_slug in CATEGORIES:
            parent = created_map.get(parent_slug)
            cat, created = Category.objects.get_or_create(
                slug=slug,
                defaults={
                    "name": name,
                    "description": description,
                    "parent": parent,
                    "is_active": True,
                },
            )
            created_map[slug] = cat
            status = "created" if created else "exists"
            parent_info = f" (parent: {parent_slug})" if parent_slug else ""
            self.stdout.write(f"  Category '{cat.name}'{parent_info} — {status}")

        return created_map

    def _seed_products(self, categories):
        from products.models.product import Product
        from products.models.inventory import InventoryRecord

        self.stdout.write("Seeding products …")

        for name, sku, description, cat_slug, unit_price, cost_price, uom, qty, threshold in PRODUCTS:
            product, created = Product.objects.get_or_create(
                sku=sku,
                defaults={
                    "name": name,
                    "description": description,
                    "category": categories.get(cat_slug),
                    "unit_price": unit_price,
                    "cost_price": cost_price,
                    "unit_of_measure": uom,
                    "is_active": True,
                },
            )

            # Set realistic stock levels.
            InventoryRecord.objects.filter(product=product).update(
                quantity_on_hand=qty,
                reorder_threshold=threshold,
                reorder_quantity=50,
            )

            status = "created" if created else "exists"
            low = " ⚠ LOW STOCK" if qty <= threshold else ""
            self.stdout.write(
                f"  Product '{product.name}' [{product.sku}] qty={qty} threshold={threshold}{low} — {status}"
            )

    def _print_credentials(self):
        self.stdout.write("\n" + "─" * 56)
        self.stdout.write(self.style.WARNING("Test credentials"))
        self.stdout.write("─" * 56)
        for user in USERS:
            self.stdout.write(
                f"  {user['role_name']:<10}  {user['email']:<30}  {user['password']}"
            )
        self.stdout.write("─" * 56)
        self.stdout.write(
            self.style.WARNING(
                "⚠  Bluetooth Mouse (ACC-MOUSE-BT-001) is intentionally low stock.\n"
                "   Use GET /api/v1/products/inventory/low-stock/ to verify."
            )
        )
