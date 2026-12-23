import hashlib
import json
from decimal import Decimal, ROUND_HALF_UP

from django.db import transaction
from rest_framework.exceptions import ValidationError

from .models import (
    Business,
    Customer,
    Inventory,
    Payment,
    Product,
    Purchase,
    PurchaseItem,
    Sale,
    SaleItem,
    StockMovement,
    Supplier,
)
from .activity import record_activity
from .discounts import calculate_discount
from .taxes import calculate_tax
from .repositories import BusinessRepository

CENT = Decimal("0.01")


def money(value):
    return Decimal(value).quantize(CENT, rounding=ROUND_HALF_UP)


def fingerprint(data):
    payload = {key: value for key, value in data.items() if key != "request_id"}
    return hashlib.sha256(json.dumps(payload, sort_keys=True, default=str).encode()).hexdigest()


def lock_products(business, lines):
    ids = [line["product_id"] for line in lines]
    if len(ids) != len(set(ids)):
        raise ValidationError({"items": "Each product may appear only once."})
    products = (
        BusinessRepository(business)
        .records(Product)
        .select_for_update()
        .filter(active=True, id__in=ids)
        .order_by("id")
    )
    by_id = {p.id: p for p in products}
    if len(by_id) != len(ids):
        raise ValidationError({"items": "A product does not exist or is inactive."})
    balances = {
        i.product_id: i
        for i in Inventory.objects.select_for_update()
        .filter(product_id__in=ids)
        .order_by("product_id")
    }
    if len(balances) != len(ids):
        raise ValidationError({"items": "An inventory balance is missing."})
    for product_id, balance in balances.items():
        by_id[product_id].inventory = balance
    return by_id


def existing_result(model, business, data):
    existing = model.objects.filter(business=business, request_id=data["request_id"]).first()
    if existing and existing.fingerprint != fingerprint(data):
        raise ValidationError({"request_id": "This request ID was used with different data."})
    return existing


@transaction.atomic
def confirm_sale(business_id, user, data):
    # Serialise confirmations per business, including invoice numbering and retries.
    business = Business.objects.select_for_update().get(pk=business_id)
    existing = existing_result(Sale, business, data)
    if existing:
        return existing
    customer_id = data.get("customer_id")
    if customer_id and not Customer.objects.filter(id=customer_id, business=business).exists():
        raise ValidationError({"customer_id": "Customer not found."})
    products = lock_products(business, data["items"])
    lines = []
    for item in data["items"]:
        product = products[item["product_id"]]
        quantity = item["quantity"]
        if quantity > product.stock:
            raise ValidationError({"items": f"Insufficient stock for {product.name}."})
        lines.append((product, quantity, money(product.price * quantity)))
    subtotal = sum((line[2] for line in lines), Decimal("0.00"))
    if subtotal >= Decimal("100000000000000"):
        raise ValidationError({"items": "Transaction subtotal is too large."})
    discount = money(
        calculate_discount(
            subtotal, data.get("discount", Decimal("0.00")), data.get("discount_type", "fixed")
        )
    )
    if discount > subtotal:
        raise ValidationError({"discount": "Discount exceeds the subtotal."})
    tax = calculate_tax(subtotal - discount, business.tax_rate)
    total = subtotal - discount + tax
    if total >= Decimal("100000000000000"):
        raise ValidationError({"items": "Transaction total is too large."})
    invoice = f"{business.invoice_prefix}-{business.next_invoice:06d}"
    business.next_invoice += 1
    business.save(update_fields=["next_invoice"])
    sale = Sale.objects.create(
        business=business,
        user=user,
        customer_id=customer_id,
        request_id=data["request_id"],
        fingerprint=fingerprint(data),
        invoice_number=invoice,
        subtotal=subtotal,
        discount=discount,
        tax=tax,
        total=total,
        payment_method=data["payment_method"],
        payment_status=data["payment_status"],
        invoice_details={
            "business_name": business.name,
            "address": business.address,
            "phone": business.phone,
            "currency": business.currency,
            "logo_data": business.logo_data,
            "footer": business.invoice_footer,
            "customer_name": Customer.objects.get(pk=customer_id).name if customer_id else "",
        },
    )
    Payment.objects.create(
        sale=sale, amount=total, method=data["payment_method"], status=data["payment_status"]
    )
    for product, quantity, subtotal_line in lines:
        SaleItem.objects.create(
            sale=sale,
            product=product,
            product_name=product.name,
            quantity=quantity,
            unit_price=product.price,
            unit_cost=product.cost,
            subtotal=subtotal_line,
        )
        product.inventory.quantity -= quantity
        product.inventory.save(update_fields=["quantity", "updated_at"])
        StockMovement.objects.create(
            business=business,
            product=product,
            user=user,
            kind="sale",
            quantity_change=-quantity,
            reference=invoice,
        )
    record_activity(business, user, "sale.confirmed", invoice)
    return sale


@transaction.atomic
def receive_purchase(business_id, user, data):
    business = Business.objects.select_for_update().get(pk=business_id)
    existing = existing_result(Purchase, business, data)
    if existing:
        return existing
    if not Supplier.objects.filter(id=data["supplier_id"], business=business).exists():
        raise ValidationError({"supplier_id": "Supplier not found."})
    products = lock_products(business, data["items"])
    lines = [
        (
            products[i["product_id"]],
            i["quantity"],
            i["unit_cost"],
            money(i["quantity"] * i["unit_cost"]),
        )
        for i in data["items"]
    ]
    total = sum((line[3] for line in lines), Decimal("0.00"))
    if total >= Decimal("100000000000000"):
        raise ValidationError({"items": "Transaction total is too large."})
    purchase = Purchase.objects.create(
        business=business,
        user=user,
        supplier_id=data["supplier_id"],
        request_id=data["request_id"],
        fingerprint=fingerprint(data),
        total=total,
    )
    Payment.objects.create(
        purchase=purchase,
        amount=total,
        method=data.get("payment_method", "cash"),
        status=data.get("payment_status", "pending"),
    )
    for product, quantity, cost, subtotal in lines:
        if product.stock + quantity >= Decimal("1000000000"):
            raise ValidationError({"items": "Stock balance exceeds the supported limit."})
        PurchaseItem.objects.create(
            purchase=purchase, product=product, quantity=quantity, unit_cost=cost, subtotal=subtotal
        )
        product.inventory.quantity += quantity
        product.inventory.save(update_fields=["quantity", "updated_at"])
        product.cost = cost
        product.save(update_fields=["cost"])
        StockMovement.objects.create(
            business=business,
            product=product,
            user=user,
            kind="purchase",
            quantity_change=quantity,
            reference=f"PUR-{purchase.pk}",
        )
    record_activity(business, user, "purchase.received", purchase.pk)
    return purchase


@transaction.atomic
def adjust_stock(business_id, user, product_id, change, reason):
    Business.objects.select_for_update().get(pk=business_id)
    product = (
        Product.objects.select_for_update().filter(id=product_id, business_id=business_id).first()
    )
    if not product:
        raise ValidationError({"product_id": "Product not found."})
    if product.stock + change < 0 or product.stock + change >= Decimal("1000000000"):
        raise ValidationError(
            {"quantity_change": "Resulting stock is outside the supported range."}
        )
    balance = Inventory.objects.select_for_update().get(product=product)
    balance.quantity += change
    balance.save(update_fields=["quantity", "updated_at"])
    movement = StockMovement.objects.create(
        business_id=business_id,
        product=product,
        user=user,
        kind="adjustment",
        quantity_change=change,
        reference="ADJUSTMENT",
        reason=reason,
    )
    record_activity(product.business, user, "stock.adjusted", movement.pk)
    return movement
