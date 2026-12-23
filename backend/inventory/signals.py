from decimal import Decimal

from django.db.models.signals import post_save
from django.dispatch import receiver

from .models import Inventory, Product, StockAlert


def refresh_stock_alert(product, quantity):
    active = product.active and Decimal(quantity) <= Decimal(product.minimum_stock)
    StockAlert.objects.update_or_create(product=product, defaults={"active": active})


@receiver(post_save, sender=Inventory, dispatch_uid="inventory_stock_alert")
def inventory_changed(sender, instance, **kwargs):
    refresh_stock_alert(instance.product, instance.quantity)


@receiver(post_save, sender=Product, dispatch_uid="product_stock_alert")
def product_changed(sender, instance, **kwargs):
    balance = Inventory.objects.filter(product=instance).values_list("quantity", flat=True).first()
    if balance is not None:
        refresh_stock_alert(instance, balance)
