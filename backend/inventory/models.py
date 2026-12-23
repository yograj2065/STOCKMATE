from django.conf import settings
from django.db import models
from django.db.models import Q
from django.utils import timezone


class Business(models.Model):
    name = models.CharField(max_length=160)
    business_type = models.CharField(max_length=100, blank=True)
    address = models.CharField(max_length=250, blank=True)
    phone = models.CharField(max_length=40, blank=True)
    email = models.EmailField(blank=True)
    created_at = models.DateTimeField(default=timezone.now, editable=False)
    currency = models.CharField(max_length=8, default="NPR")
    tax_rate = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    invoice_prefix = models.CharField(max_length=12, default="INV")
    invoice_footer = models.CharField(max_length=250, blank=True)
    logo_data = models.TextField(blank=True)
    next_invoice = models.PositiveBigIntegerField(default=1)

    @property
    def code(self):
        return str(self.pk + 100) if self.pk else ""


class Membership(models.Model):
    class Role(models.TextChoices):
        ADMIN = "admin", "Administrator"
        STAFF = "staff", "Cashier"

    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    business = models.ForeignKey(Business, on_delete=models.PROTECT, related_name="members")
    login_name = models.CharField(max_length=150)
    role = models.CharField(max_length=10, choices=Role.choices, default=Role.STAFF)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["business", "login_name"], name="unique_business_login")
        ]

    def save(self, *args, **kwargs):
        if not self.login_name:
            self.login_name = self.user.username
        super().save(*args, **kwargs)


class Category(models.Model):
    business = models.ForeignKey(Business, on_delete=models.PROTECT)
    name = models.CharField(max_length=100)
    description = models.CharField(max_length=250, blank=True)
    active = models.BooleanField(default=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["business", "name"], name="unique_category")]


class Product(models.Model):
    business = models.ForeignKey(Business, on_delete=models.PROTECT)
    category = models.ForeignKey(Category, on_delete=models.PROTECT, null=True, blank=True)
    name = models.CharField(max_length=160)
    code = models.CharField(max_length=60)
    unit = models.CharField(max_length=30, default="pcs")
    cost = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    price = models.DecimalField(max_digits=12, decimal_places=2)
    minimum_stock = models.DecimalField(max_digits=12, decimal_places=3, default=5)
    active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["business", "code"], name="unique_product_code"),
            models.CheckConstraint(condition=Q(price__gte=0), name="price_nonnegative"),
        ]

    @property
    def stock(self):
        return self.inventory.quantity


class Inventory(models.Model):
    product = models.OneToOneField(Product, on_delete=models.PROTECT, related_name="inventory")
    quantity = models.DecimalField(max_digits=12, decimal_places=3, default=0)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.CheckConstraint(condition=Q(quantity__gte=0), name="stock_nonnegative")
        ]


class Customer(models.Model):
    business = models.ForeignKey(Business, on_delete=models.PROTECT)
    name = models.CharField(max_length=160)
    phone = models.CharField(max_length=40, blank=True)
    address = models.CharField(max_length=250, blank=True)


class Supplier(models.Model):
    business = models.ForeignKey(Business, on_delete=models.PROTECT)
    name = models.CharField(max_length=160)
    phone = models.CharField(max_length=40, blank=True)
    address = models.CharField(max_length=250, blank=True)


class Purchase(models.Model):
    business = models.ForeignKey(Business, on_delete=models.PROTECT)
    supplier = models.ForeignKey(Supplier, on_delete=models.PROTECT)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    request_id = models.UUIDField()
    fingerprint = models.CharField(max_length=64)
    total = models.DecimalField(max_digits=16, decimal_places=2)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["business", "request_id"], name="unique_purchase_request"
            )
        ]


class PurchaseItem(models.Model):
    purchase = models.ForeignKey(Purchase, on_delete=models.PROTECT, related_name="items")
    product = models.ForeignKey(Product, on_delete=models.PROTECT)
    quantity = models.DecimalField(max_digits=12, decimal_places=3)
    unit_cost = models.DecimalField(max_digits=12, decimal_places=2)
    subtotal = models.DecimalField(max_digits=16, decimal_places=2)


class Sale(models.Model):
    business = models.ForeignKey(Business, on_delete=models.PROTECT)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    customer = models.ForeignKey(Customer, on_delete=models.PROTECT, null=True, blank=True)
    request_id = models.UUIDField()
    fingerprint = models.CharField(max_length=64)
    invoice_number = models.CharField(max_length=40)
    invoice_details = models.JSONField(default=dict, blank=True)
    subtotal = models.DecimalField(max_digits=16, decimal_places=2)
    discount = models.DecimalField(max_digits=16, decimal_places=2, default=0)
    tax = models.DecimalField(max_digits=16, decimal_places=2, default=0)
    total = models.DecimalField(max_digits=16, decimal_places=2)
    payment_method = models.CharField(max_length=20, default="cash")
    payment_status = models.CharField(max_length=20, default="paid")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["business", "request_id"], name="unique_sale_request"),
            models.UniqueConstraint(fields=["business", "invoice_number"], name="unique_invoice"),
        ]


class SaleItem(models.Model):
    sale = models.ForeignKey(Sale, on_delete=models.PROTECT, related_name="items")
    product = models.ForeignKey(Product, on_delete=models.PROTECT)
    product_name = models.CharField(max_length=160)
    quantity = models.DecimalField(max_digits=12, decimal_places=3)
    unit_price = models.DecimalField(max_digits=12, decimal_places=2)
    unit_cost = models.DecimalField(max_digits=12, decimal_places=2)
    subtotal = models.DecimalField(max_digits=16, decimal_places=2)


class Payment(models.Model):
    sale = models.OneToOneField(
        Sale, on_delete=models.PROTECT, null=True, blank=True, related_name="payment"
    )
    purchase = models.OneToOneField(
        Purchase, on_delete=models.PROTECT, null=True, blank=True, related_name="payment"
    )
    amount = models.DecimalField(max_digits=16, decimal_places=2)
    method = models.CharField(max_length=20)
    status = models.CharField(max_length=20)
    updated_at = models.DateTimeField(auto_now=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=(
                    Q(sale__isnull=False, purchase__isnull=True)
                    | Q(sale__isnull=True, purchase__isnull=False)
                ),
                name="payment_one_transaction",
            )
        ]


class StockMovement(models.Model):
    business = models.ForeignKey(Business, on_delete=models.PROTECT)
    product = models.ForeignKey(Product, on_delete=models.PROTECT, related_name="movements")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    kind = models.CharField(max_length=20)
    quantity_change = models.DecimalField(max_digits=12, decimal_places=3)
    reference = models.CharField(max_length=80)
    reason = models.CharField(max_length=250, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)


class StockAlert(models.Model):
    product = models.OneToOneField(Product, on_delete=models.CASCADE, related_name="stock_alert")
    active = models.BooleanField(default=False)
    updated_at = models.DateTimeField(auto_now=True)


class ActivityEvent(models.Model):
    business = models.ForeignKey(Business, on_delete=models.PROTECT)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    action = models.CharField(max_length=50)
    reference = models.CharField(max_length=100, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [models.Index(fields=["business", "-created_at"], name="activity_business_date")]
