from datetime import timedelta
from decimal import Decimal
from uuid import uuid4

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from inventory.models import (
    Business,
    Membership,
    Category,
    Inventory,
    Product,
    Supplier,
    Customer,
    Sale,
)
from inventory.services import receive_purchase, confirm_sale


class Command(BaseCommand):
    help = "Create a local demonstration business and sample transactions."

    @transaction.atomic
    def handle(self, *args, **options):
        if not settings.DEBUG:
            raise CommandError("Demo data is disabled when DEBUG is off.")
        User = get_user_model()
        if User.objects.filter(username__in=["admin_demo", "cashier_demo"]).exists():
            self.stdout.write("Demo accounts already exist; no data changed.")
            return
        business = Business.objects.create(
            name="Evergreen Retail", address="Kathmandu, Nepal", currency="NPR", tax_rate=0
        )
        admin = User.objects.create_user(
            "admin_demo", password="StockMateDemo!27", first_name="Yograj"
        )
        cashier = User.objects.create_user(
            "cashier_demo", password="CashierDemo!27", first_name="Cashier"
        )
        Membership.objects.create(user=admin, business=business, role="admin")
        Membership.objects.create(user=cashier, business=business, role="staff")
        categories = {
            name: Category.objects.create(business=business, name=name)
            for name in ["Groceries", "Beverages", "Household", "Personal care"]
        }
        rows = [
            ("Basmati Rice", "GR-001", "Groceries", "kg", "85", "110", "60", "10"),
            ("Sunflower Oil", "GR-002", "Groceries", "bottle", "190", "245", "18", "8"),
            ("Milk 1L", "BV-001", "Beverages", "pack", "70", "85", "12", "15"),
            ("Hand Soap", "PC-001", "Personal care", "pcs", "55", "80", "24", "8"),
            ("Black Tea", "BV-002", "Beverages", "pack", "120", "155", "9", "10"),
            ("Dishwash Liquid", "HH-001", "Household", "bottle", "95", "125", "20", "5"),
            ("Sugar", "GR-003", "Groceries", "kg", "75", "95", "35", "10"),
            ("Laundry Powder", "HH-002", "Household", "pack", "110", "145", "14", "5"),
        ]
        products = []
        for name, code, cat, unit, cost, price, stock, minimum in rows:
            products.append(
                Product.objects.create(
                    business=business,
                    name=name,
                    code=code,
                    category=categories[cat],
                    unit=unit,
                    cost=cost,
                    price=price,
                    minimum_stock=minimum,
                )
            )
            Inventory.objects.create(product=products[-1])
        supplier = Supplier.objects.create(
            business=business, name="Himalayan Wholesale", phone="9800000000"
        )
        Customer.objects.create(business=business, name="Walk-in customer")
        receive_purchase(
            business.id,
            admin,
            {
                "request_id": uuid4(),
                "supplier_id": supplier.id,
                "items": [
                    {"product_id": p.id, "quantity": Decimal(row[6]), "unit_cost": Decimal(row[4])}
                    for p, row in zip(products, rows)
                ],
            },
        )
        for day in range(7):
            for n in range(1 + day % 3):
                p = products[(day + n) % len(products)]
                # Keep the low-stock examples available after the historical demo sales.
                sale = confirm_sale(
                    business.id,
                    cashier,
                    {
                        "request_id": uuid4(),
                        "items": [{"product_id": p.id, "quantity": Decimal("1")}],
                        "discount": Decimal("0"),
                        "payment_method": "cash",
                        "payment_status": "paid",
                    },
                )
                Sale.objects.filter(pk=sale.pk).update(
                    created_at=timezone.now() - timedelta(days=day, hours=n)
                )
        self.stdout.write(
            self.style.SUCCESS(
                "Demo ready: admin_demo / StockMateDemo!27 or cashier_demo / CashierDemo!27"
            )
        )
