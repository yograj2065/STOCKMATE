from decimal import Decimal
from uuid import uuid4
import base64
from io import BytesIO
import re
from django.contrib.auth import get_user_model, password_validation
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from rest_framework import serializers

from .models import (
    Business,
    Membership,
    Category,
    Product,
    Customer,
    Supplier,
    Sale,
    SaleItem,
    Purchase,
    PurchaseItem,
    StockMovement,
)

User = get_user_model()


class LoginSerializer(serializers.Serializer):
    business_code = serializers.RegexField(r"^[1-9][0-9]{2,17}$")
    username = serializers.CharField(max_length=150)
    password = serializers.CharField(max_length=256, trim_whitespace=False, write_only=True)


class BusinessSerializer(serializers.ModelSerializer):
    code = serializers.CharField(read_only=True)
    tax_rate = serializers.DecimalField(
        max_digits=5, decimal_places=2, min_value=Decimal("0"), max_value=Decimal("100")
    )

    class Meta:
        model = Business
        fields = [
            "id",
            "code",
            "name",
            "business_type",
            "address",
            "phone",
            "email",
            "created_at",
            "currency",
            "tax_rate",
            "invoice_prefix",
            "invoice_footer",
            "logo_data",
        ]
        read_only_fields = ["id", "created_at"]

    def validate_invoice_prefix(self, value):
        if not re.fullmatch(r"[A-Z0-9]{1,12}", value):
            raise serializers.ValidationError("Use 1–12 uppercase letters or digits.")
        return value

    def validate_logo_data(self, value):
        if not value:
            return ""
        from PIL import Image

        match = re.fullmatch(r"data:image/(png|jpeg);base64,([A-Za-z0-9+/=]+)", value)
        if not match or len(value) > 280000:
            raise serializers.ValidationError("Use a PNG or JPEG logo smaller than 200 KB.")
        try:
            raw = base64.b64decode(match.group(2), validate=True)
            with Image.open(BytesIO(raw)) as image:
                if image.format not in ("PNG", "JPEG") or image.width * image.height > 4000000:
                    raise ValueError()
                image.verify()
        except (ValueError, OSError, Image.DecompressionBombError):
            raise serializers.ValidationError("Invalid or oversized image.")
        return value


class ScopedSerializer(serializers.ModelSerializer):
    def create(self, validated_data):
        return self.Meta.model.objects.create(business=self.context["business"], **validated_data)


class CategorySerializer(ScopedSerializer):
    class Meta:
        model = Category
        fields = ["id", "name", "description", "active"]
        read_only_fields = ["id"]
        validators = []

    def validate_name(self, value):
        qs = Category.objects.filter(business=self.context["business"], name=value)
        if self.instance:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError("Category already exists.")
        return value


class ProductSerializer(ScopedSerializer):
    stock = serializers.DecimalField(
        source="inventory.quantity", max_digits=12, decimal_places=3, read_only=True
    )
    category_name = serializers.CharField(source="category.name", read_only=True, default="")
    cost = serializers.DecimalField(max_digits=12, decimal_places=2, min_value=Decimal("0"))
    price = serializers.DecimalField(max_digits=12, decimal_places=2, min_value=Decimal("0"))
    minimum_stock = serializers.DecimalField(
        max_digits=12, decimal_places=3, min_value=Decimal("0")
    )

    class Meta:
        model = Product
        fields = [
            "id",
            "name",
            "code",
            "category",
            "category_name",
            "unit",
            "cost",
            "price",
            "minimum_stock",
            "stock",
            "active",
        ]
        read_only_fields = ["id", "stock"]
        validators = []

    def to_representation(self, instance):
        data = super().to_representation(instance)
        request = self.context.get("request")
        if (
            request
            and hasattr(request.user, "membership")
            and request.user.membership.role != Membership.Role.ADMIN
        ):
            data.pop("cost", None)
        return data

    def validate_category(self, value):
        if value and value.business_id != self.context["business"].id:
            raise serializers.ValidationError("Category not found.")
        if (
            value
            and not value.active
            and (not self.instance or self.instance.category_id != value.pk)
        ):
            raise serializers.ValidationError("This category is inactive.")
        return value

    def validate_code(self, value):
        qs = Product.objects.filter(business=self.context["business"], code=value)
        if self.instance:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError("Product code already exists.")
        return value

    def update(self, instance, validated_data):
        # Never write a stale stock balance when editing catalogue metadata.
        for field, value in validated_data.items():
            setattr(instance, field, value)
        if validated_data:
            instance.save(update_fields=list(validated_data))
        return instance

    @transaction.atomic
    def create(self, validated_data):
        from .models import Inventory

        product = super().create(validated_data)
        Inventory.objects.create(product=product)
        return product


class CustomerSerializer(ScopedSerializer):
    class Meta:
        model = Customer
        fields = ["id", "name", "phone", "address"]
        read_only_fields = ["id"]


class SupplierSerializer(ScopedSerializer):
    class Meta:
        model = Supplier
        fields = ["id", "name", "phone", "address"]
        read_only_fields = ["id"]


class SaleItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = SaleItem
        fields = ["product", "product_name", "quantity", "unit_price", "subtotal"]


class SaleSerializer(serializers.ModelSerializer):
    items = SaleItemSerializer(many=True, read_only=True)
    cashier = serializers.CharField(source="user.membership.login_name", read_only=True)
    customer_name = serializers.SerializerMethodField()

    def get_customer_name(self, obj):
        return (obj.invoice_details or {}).get(
            "customer_name", obj.customer.name if obj.customer else ""
        )

    class Meta:
        model = Sale
        fields = [
            "id",
            "invoice_number",
            "customer",
            "customer_name",
            "cashier",
            "subtotal",
            "discount",
            "tax",
            "total",
            "payment_method",
            "payment_status",
            "created_at",
            "items",
            "invoice_details",
        ]


class PurchaseItemSerializer(serializers.ModelSerializer):
    product_name = serializers.CharField(source="product.name", read_only=True)

    class Meta:
        model = PurchaseItem
        fields = ["product", "product_name", "quantity", "unit_cost", "subtotal"]


class PurchaseSerializer(serializers.ModelSerializer):
    items = PurchaseItemSerializer(many=True, read_only=True)
    supplier_name = serializers.CharField(source="supplier.name", read_only=True)
    payment_method = serializers.CharField(source="payment.method", read_only=True)
    payment_status = serializers.CharField(source="payment.status", read_only=True)

    class Meta:
        model = Purchase
        fields = [
            "id",
            "supplier",
            "supplier_name",
            "total",
            "created_at",
            "items",
            "payment_method",
            "payment_status",
        ]


class LineInput(serializers.Serializer):
    product_id = serializers.IntegerField(min_value=1)
    quantity = serializers.DecimalField(max_digits=12, decimal_places=3, min_value=Decimal("0.001"))


class PurchaseLineInput(LineInput):
    unit_cost = serializers.DecimalField(max_digits=12, decimal_places=2, min_value=Decimal("0"))


class SaleInput(serializers.Serializer):
    request_id = serializers.UUIDField()
    customer_id = serializers.IntegerField(min_value=1, required=False, allow_null=True)
    items = LineInput(many=True, allow_empty=False, max_length=100)
    discount = serializers.DecimalField(
        max_digits=16, decimal_places=2, min_value=Decimal("0"), default=Decimal("0.00")
    )
    discount_type = serializers.ChoiceField(choices=["fixed", "percent"], required=False)
    payment_method = serializers.ChoiceField(choices=["cash", "card", "other"], default="cash")
    payment_status = serializers.ChoiceField(choices=["paid", "pending"], default="paid")

    def validate(self, data):
        if data.get("discount_type") == "percent" and data["discount"] > 100:
            raise serializers.ValidationError({"discount": "Percentage must be between 0 and 100."})
        return data


class PurchaseInput(serializers.Serializer):
    request_id = serializers.UUIDField()
    supplier_id = serializers.IntegerField(min_value=1)
    items = PurchaseLineInput(many=True, allow_empty=False, max_length=100)
    payment_method = serializers.ChoiceField(choices=["cash", "card", "other"], default="cash")
    payment_status = serializers.ChoiceField(choices=["paid", "pending"], default="pending")


class AdjustmentInput(serializers.Serializer):
    product_id = serializers.IntegerField(min_value=1)
    quantity_change = serializers.DecimalField(max_digits=12, decimal_places=3)
    reason = serializers.CharField(max_length=250)

    def validate_quantity_change(self, value):
        if not value:
            raise serializers.ValidationError("Enter a nonzero adjustment.")
        return value


class SettlementInput(serializers.Serializer):
    payment_method = serializers.ChoiceField(choices=["cash", "card", "other"])


class MovementSerializer(serializers.ModelSerializer):
    product_name = serializers.CharField(source="product.name", read_only=True)
    username = serializers.CharField(source="user.membership.login_name", read_only=True)

    class Meta:
        model = StockMovement
        fields = [
            "id",
            "product",
            "product_name",
            "kind",
            "quantity_change",
            "reference",
            "reason",
            "username",
            "created_at",
        ]


class StaffSerializer(serializers.Serializer):
    business_code = serializers.CharField(write_only=True, required=False)
    id = serializers.IntegerField(read_only=True)
    username = serializers.CharField(max_length=150)
    name = serializers.CharField(max_length=150, required=False, allow_blank=True)
    email = serializers.EmailField(required=False, allow_blank=True)
    password = serializers.CharField(write_only=True, min_length=8)
    role = serializers.ChoiceField(choices=Membership.Role.choices, default=Membership.Role.STAFF)

    def validate_username(self, value):
        if Membership.objects.filter(business=self.context["business"], login_name=value).exists():
            raise serializers.ValidationError("Username already exists.")
        return value

    def validate_business_code(self, value):
        if value != self.context["business"].code:
            raise serializers.ValidationError("Business code does not match your account.")
        return value

    def validate(self, data):
        try:
            password_validation.validate_password(data["password"], User(username=data["username"]))
        except DjangoValidationError as exc:
            raise serializers.ValidationError({"password": exc.messages}) from exc
        return data

    @transaction.atomic
    def create(self, validated_data):
        user = User.objects.create_user(
            username=f"sm_{uuid4().hex}",
            password=validated_data["password"],
            first_name=validated_data.get("name", ""),
            email=validated_data.get("email", ""),
        )
        Membership.objects.create(
            user=user,
            business=self.context["business"],
            login_name=validated_data["username"],
            role=validated_data["role"],
        )
        return user

    def to_representation(self, instance):
        return {
            "id": instance.id,
            "username": instance.membership.login_name,
            "name": instance.first_name,
            "email": instance.email,
            "role": instance.membership.role,
        }


class BusinessRegistrationSerializer(serializers.Serializer):
    business_name = serializers.CharField(max_length=160)
    username = serializers.CharField(max_length=150)
    name = serializers.CharField(max_length=150)
    email = serializers.EmailField(required=False, allow_blank=True)
    password = serializers.CharField(write_only=True, trim_whitespace=False)

    def validate(self, data):
        user = User(username=data["username"], first_name=data["name"])
        try:
            user.full_clean(exclude=["password"], validate_unique=False)
            password_validation.validate_password(data["password"], user)
        except DjangoValidationError as exc:
            raise serializers.ValidationError({"account": exc.messages}) from exc
        return data

    @transaction.atomic
    def create(self, data):
        business = Business.objects.create(name=data["business_name"])
        user = User.objects.create_user(
            username=f"sm_{uuid4().hex}",
            first_name=data["name"],
            password=data["password"],
            email=data.get("email", ""),
        )
        Membership.objects.create(
            user=user, business=business, login_name=data["username"], role=Membership.Role.ADMIN
        )
        return user


class StaffUpdateSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=150, required=False, allow_blank=True)
    email = serializers.EmailField(required=False, allow_blank=True)
    role = serializers.ChoiceField(choices=Membership.Role.choices, required=False)
    active = serializers.BooleanField(required=False)
    password = serializers.CharField(write_only=True, required=False, trim_whitespace=False)

    def validate_password(self, value):
        try:
            password_validation.validate_password(value, self.context["user"])
        except DjangoValidationError as exc:
            raise serializers.ValidationError(exc.messages) from exc
        return value
