from datetime import date, timedelta
from decimal import Decimal

from django.contrib.auth import authenticate
from django.db.models import Sum, Count
from django.db import transaction
from django.db.models.deletion import ProtectedError
from django.utils import timezone
from rest_framework import status, viewsets
from rest_framework.authtoken.models import Token
from rest_framework.permissions import AllowAny, BasePermission
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError

from .models import (
    Membership,
    Category,
    Payment,
    Product,
    Customer,
    Supplier,
    Sale,
    SaleItem,
    Purchase,
    StockMovement,
)
from . import serializers as s
from .services import confirm_sale, receive_purchase, adjust_stock
from .activity import record_activity
from .repositories import BusinessRepository
from .models import ActivityEvent


class IsMember(BasePermission):
    def has_permission(self, request, view):
        return bool(request.user.is_authenticated and hasattr(request.user, "membership"))


class IsBusinessAdmin(IsMember):
    def has_permission(self, request, view):
        return (
            super().has_permission(request, view)
            and request.user.membership.role == Membership.Role.ADMIN
        )


class MemberView(APIView):
    permission_classes = [IsMember]

    @property
    def business(self):
        return self.request.user.membership.business


def user_info(user):
    m = user.membership
    return {
        "id": user.id,
        "username": m.login_name,
        "name": user.first_name or m.login_name,
        "role": m.role,
        "business": s.BusinessSerializer(m.business).data,
    }


class LoginView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "login"

    def post(self, request):
        data = s.LoginSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        code = data.validated_data["business_code"]
        username = data.validated_data["username"]
        member = None
        if (
            code.isascii()
            and code.isdigit()
            and len(code) <= 18
            and int(code) > 100
            and isinstance(username, str)
        ):
            member = (
                Membership.objects.select_related("user")
                .filter(business_id=int(code) - 100, login_name=username)
                .first()
            )
        user = (
            authenticate(
                request, username=member.user.username, password=data.validated_data["password"]
            )
            if member
            else None
        )
        if not user or not hasattr(user, "membership"):
            return Response({"detail": "Invalid credentials."}, status=status.HTTP_401_UNAUTHORIZED)
        from django.conf import settings

        Token.objects.filter(
            user=user, created__lte=timezone.now() - timedelta(hours=settings.STOCKMATE_TOKEN_HOURS)
        ).delete()
        token, _ = Token.objects.get_or_create(user=user)
        record_activity(user.membership.business, user, "login")
        return Response({"token": token.key, "user": user_info(user)})


class RegisterBusinessView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "register"

    def post(self, request):
        data = s.BusinessRegistrationSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        user = data.save()
        token = Token.objects.create(user=user)
        record_activity(user.membership.business, user, "business.registered")
        return Response(
            {"token": token.key, "user": user_info(user)}, status=status.HTTP_201_CREATED
        )


class MeView(MemberView):
    def get(self, request):
        return Response(user_info(request.user))


class LogoutView(MemberView):
    def post(self, request):
        record_activity(request.user.membership.business, request.user, "logout")
        Token.objects.filter(user=request.user).delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class BusinessView(MemberView):
    permission_classes = [IsBusinessAdmin]

    def get(self, request):
        return Response(s.BusinessSerializer(self.business).data)

    def patch(self, request):
        serializer = s.BusinessSerializer(self.business, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        record_activity(self.business, request.user, "business.updated")
        return Response(serializer.data)


class ScopedViewSet(viewsets.ModelViewSet):
    permission_classes = [IsMember]
    model = None
    admin_write = True

    @property
    def business(self):
        return self.request.user.membership.business

    def get_permissions(self):
        if self.admin_write and self.action not in ("list", "retrieve"):
            return [IsBusinessAdmin()]
        return [IsMember()]

    def get_queryset(self):
        qs = BusinessRepository(self.business).records(self.model).order_by("id")
        if self.model is Product:
            qs = qs.select_related("inventory", "category")
        search = self.request.query_params.get("search", "").strip()
        if search and self.model is Product:
            from django.db.models import Q

            qs = qs.filter(Q(name__icontains=search) | Q(code__icontains=search))
        return qs

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context["business"] = self.business
        return context

    def destroy(self, request, *args, **kwargs):
        try:
            obj = self.get_object()
            reference = obj.pk
            response = super().destroy(request, *args, **kwargs)
            record_activity(
                self.business, request.user, self.model.__name__.lower() + ".deleted", reference
            )
            return response
        except ProtectedError:
            return Response(
                {"detail": "This record is referenced by a transaction."},
                status=status.HTTP_409_CONFLICT,
            )

    def perform_create(self, serializer):
        obj = serializer.save()
        record_activity(
            self.business, self.request.user, self.model.__name__.lower() + ".created", obj.pk
        )

    def perform_update(self, serializer):
        obj = serializer.save()
        record_activity(
            self.business, self.request.user, self.model.__name__.lower() + ".updated", obj.pk
        )


class CategoryViewSet(ScopedViewSet):
    model = Category
    serializer_class = s.CategorySerializer


class ProductViewSet(ScopedViewSet):
    model = Product
    serializer_class = s.ProductSerializer

    def destroy(self, request, *args, **kwargs):
        product = self.get_object()
        product.active = False
        product.save(update_fields=["active"])
        record_activity(self.business, request.user, "product.deactivated", product.pk)
        return Response(status=status.HTTP_204_NO_CONTENT)


class CustomerViewSet(ScopedViewSet):
    model = Customer
    serializer_class = s.CustomerSerializer
    admin_write = False


class SupplierViewSet(ScopedViewSet):
    model = Supplier
    serializer_class = s.SupplierSerializer


def date_filter(qs, request):
    try:
        start = (
            date.fromisoformat(request.query_params["start"])
            if request.query_params.get("start")
            else None
        )
        end = (
            date.fromisoformat(request.query_params["end"])
            if request.query_params.get("end")
            else None
        )
    except ValueError:
        raise ValidationError({"date": "Use YYYY-MM-DD."})
    if start and end and start > end:
        raise ValidationError({"date": "Start must precede or equal end."})
    if start:
        qs = qs.filter(created_at__date__gte=start)
    if end:
        qs = qs.filter(created_at__date__lte=end)
    return qs


class SaleViewSet(viewsets.ViewSet):
    permission_classes = [IsMember]

    def queryset(self, request):
        qs = Sale.objects.filter(business=request.user.membership.business)
        if request.user.membership.role != Membership.Role.ADMIN:
            qs = qs.filter(user=request.user)
        return qs.select_related("user", "customer").prefetch_related("items")

    def list(self, request):
        return Response(
            s.SaleSerializer(
                date_filter(self.queryset(request), request).order_by("-id")[:500], many=True
            ).data
        )

    def retrieve(self, request, pk=None):
        from django.shortcuts import get_object_or_404

        return Response(s.SaleSerializer(get_object_or_404(self.queryset(request), pk=pk)).data)

    @action(detail=True, methods=["get"], url_path="invoice-pdf")
    def invoice_pdf(self, request, pk=None):
        from django.shortcuts import get_object_or_404
        from django.http import HttpResponse
        from .invoice_renderers import invoice_renderer

        sale = get_object_or_404(self.queryset(request).select_related("business"), pk=pk)
        renderer = invoice_renderer("pdf")
        response = HttpResponse(renderer.render(sale), content_type=renderer.content_type)
        response["Content-Disposition"] = f'attachment; filename="{sale.invoice_number}.pdf"'
        return response

    @action(detail=True, methods=["get"], url_path="invoice-print")
    def invoice_print(self, request, pk=None):
        from django.shortcuts import get_object_or_404
        from django.http import HttpResponse
        from .invoice_renderers import invoice_renderer

        sale = get_object_or_404(self.queryset(request).select_related("business"), pk=pk)
        renderer = invoice_renderer("print")
        return HttpResponse(renderer.render(sale), content_type=renderer.content_type)

    def create(self, request):
        data = s.SaleInput(data=request.data)
        data.is_valid(raise_exception=True)
        sale = confirm_sale(request.user.membership.business_id, request.user, data.validated_data)
        return Response(s.SaleSerializer(sale).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"])
    def settle(self, request, pk=None):
        from django.shortcuts import get_object_or_404

        data = s.SettlementInput(data=request.data)
        data.is_valid(raise_exception=True)
        with transaction.atomic():
            permitted = Sale.objects.select_for_update().filter(
                business=request.user.membership.business
            )
            if request.user.membership.role != Membership.Role.ADMIN:
                permitted = permitted.filter(user=request.user)
            sale = get_object_or_404(permitted, pk=pk)
            method = data.validated_data["payment_method"]
            if sale.payment_status == "paid" and sale.payment_method != method:
                raise ValidationError({"payment_method": "This sale is already paid."})
            sale.payment_status = "paid"
            sale.payment_method = method
            sale.save(update_fields=["payment_status", "payment_method"])
            Payment.objects.filter(sale=sale).update(
                method=method, status="paid", updated_at=timezone.now()
            )
            record_activity(
                request.user.membership.business, request.user, "sale.paid", sale.invoice_number
            )
            result = s.SaleSerializer(sale).data
        return Response(result)

    @action(detail=False, methods=["get"], url_path="request-status")
    def request_status(self, request):
        import uuid

        try:
            request_id = uuid.UUID(request.query_params.get("request_id", ""))
        except (ValueError, TypeError):
            raise ValidationError({"request_id": "Enter a valid UUID."})
        sale = self.queryset(request).filter(request_id=request_id).first()
        return Response(
            {"found": bool(sale), "sale": s.SaleSerializer(sale).data if sale else None}
        )


class PurchaseViewSet(viewsets.ViewSet):
    permission_classes = [IsBusinessAdmin]

    def list(self, request):
        qs = (
            Purchase.objects.filter(business=request.user.membership.business)
            .select_related("supplier")
            .prefetch_related("items")
        )
        return Response(
            s.PurchaseSerializer(date_filter(qs, request).order_by("-id")[:500], many=True).data
        )

    def create(self, request):
        data = s.PurchaseInput(data=request.data)
        data.is_valid(raise_exception=True)
        purchase = receive_purchase(
            request.user.membership.business_id, request.user, data.validated_data
        )
        return Response(s.PurchaseSerializer(purchase).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"])
    def settle(self, request, pk=None):
        from django.shortcuts import get_object_or_404

        data = s.SettlementInput(data=request.data)
        data.is_valid(raise_exception=True)
        with transaction.atomic():
            purchase = get_object_or_404(
                Purchase.objects.filter(business=request.user.membership.business), pk=pk
            )
            payment = Payment.objects.select_for_update().get(purchase=purchase)
            method = data.validated_data["payment_method"]
            if payment.status == "paid" and payment.method != method:
                raise ValidationError({"payment_method": "This purchase is already paid."})
            payment.method, payment.status = method, "paid"
            payment.save(update_fields=["method", "status", "updated_at"])
            record_activity(
                request.user.membership.business, request.user, "purchase.paid", purchase.pk
            )
            result = s.PurchaseSerializer(purchase).data
        return Response(result)

    @action(detail=False, methods=["get"], url_path="request-status")
    def request_status(self, request):
        import uuid

        try:
            request_id = uuid.UUID(request.query_params.get("request_id", ""))
        except (ValueError, TypeError):
            raise ValidationError({"request_id": "Enter a valid UUID."})
        purchase = Purchase.objects.filter(
            business=request.user.membership.business, request_id=request_id
        ).first()
        return Response(
            {
                "found": bool(purchase),
                "purchase": s.PurchaseSerializer(purchase).data if purchase else None,
            }
        )


class AdjustmentView(MemberView):
    permission_classes = [IsBusinessAdmin]

    def post(self, request):
        data = s.AdjustmentInput(data=request.data)
        data.is_valid(raise_exception=True)
        movement = adjust_stock(self.business.id, request.user, **data.validated_data)
        return Response(s.MovementSerializer(movement).data, status=status.HTTP_201_CREATED)


class MovementView(MemberView):
    permission_classes = [IsBusinessAdmin]

    def get(self, request):
        qs = StockMovement.objects.filter(business=self.business).select_related("product", "user")
        if request.query_params.get("product"):
            try:
                qs = qs.filter(product_id=int(request.query_params["product"]))
            except ValueError:
                raise ValidationError({"product": "Invalid product ID."})
        return Response(
            s.MovementSerializer(date_filter(qs, request).order_by("-id")[:500], many=True).data
        )


class DashboardView(MemberView):
    permission_classes = [IsBusinessAdmin]

    def get(self, request):
        products = Product.objects.filter(business=self.business, active=True)
        sales = date_filter(Sale.objects.filter(business=self.business), request)
        purchases = date_filter(Purchase.objects.filter(business=self.business), request)
        totals = sales.aggregate(revenue=Sum("total"), count=Count("id"))
        low = products.filter(stock_alert__active=True)
        daily = (
            sales.values("created_at__date")
            .annotate(total=Sum("total"), count=Count("id"))
            .order_by("created_at__date")
        )
        return Response(
            {
                "product_count": products.count(),
                "low_stock_count": low.count(),
                "revenue": str(totals["revenue"] or Decimal("0.00")),
                "sale_count": totals["count"],
                "purchase_total": str(
                    purchases.aggregate(total=Sum("total"))["total"] or Decimal("0.00")
                ),
                "low_stock": s.ProductSerializer(
                    low.select_related("inventory", "category").order_by("inventory__quantity")[
                        :10
                    ],
                    many=True,
                ).data,
                "daily_sales": list(daily),
                "recent_sales": s.SaleSerializer(
                    sales.select_related("user", "customer")
                    .prefetch_related("items")
                    .order_by("-id")[:8],
                    many=True,
                ).data,
                "today": timezone.localdate(),
            }
        )


class InventoryReportView(MemberView):
    permission_classes = [IsBusinessAdmin]

    def get(self, request):
        from decimal import Decimal

        movements = date_filter(StockMovement.objects.filter(business=self.business), request)
        changes = movements.values("product_id", "kind").annotate(total=Sum("quantity_change"))
        totals = {}
        for row in changes:
            totals.setdefault(row["product_id"], {})[row["kind"]] = row["total"]
        products = (
            Product.objects.filter(business=self.business)
            .select_related("inventory")
            .order_by("name")
        )
        return Response(
            [
                {
                    "id": p.id,
                    "name": p.name,
                    "code": p.code,
                    "unit": p.unit,
                    "current_stock": str(p.stock),
                    "minimum_stock": str(p.minimum_stock),
                    "low_stock": p.stock <= p.minimum_stock,
                    "purchased": str(totals.get(p.id, {}).get("purchase", Decimal("0"))),
                    "sold": str(-totals.get(p.id, {}).get("sale", Decimal("0"))),
                    "adjusted": str(totals.get(p.id, {}).get("adjustment", Decimal("0"))),
                }
                for p in products
            ]
        )


class ProductSalesReportView(MemberView):
    permission_classes = [IsBusinessAdmin]

    def get(self, request):
        sales = date_filter(Sale.objects.filter(business=self.business), request)
        rows = (
            SaleItem.objects.filter(sale__in=sales)
            .values("product_id", "product__name")
            .annotate(quantity=Sum("quantity"), gross=Sum("subtotal"))
            .order_by("-gross", "product_id")
        )
        return Response(
            [
                {
                    "product_id": r["product_id"],
                    "name": r["product__name"],
                    "quantity": str(r["quantity"]),
                    "gross": str(r["gross"]),
                }
                for r in rows
            ]
        )


class ReportExportView(MemberView):
    permission_classes = [IsBusinessAdmin]

    def get(self, request, kind):
        from .reports import export_report

        return export_report(request, self.business, kind)


class StaffView(MemberView):
    permission_classes = [IsBusinessAdmin]

    def get(self, request):
        members = Membership.objects.filter(business=self.business).select_related("user")
        return Response(
            [
                {
                    "id": m.user_id,
                    "username": m.login_name,
                    "name": m.user.first_name,
                    "email": m.user.email,
                    "role": m.role,
                    "active": m.user.is_active,
                }
                for m in members
            ]
        )

    def post(self, request):
        serializer = s.StaffSerializer(data=request.data, context={"business": self.business})
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        record_activity(self.business, request.user, "staff.created", user.pk)
        return Response(serializer.to_representation(user), status=status.HTTP_201_CREATED)


class StaffDetailView(MemberView):
    permission_classes = [IsBusinessAdmin]

    def patch(self, request, pk):
        from django.shortcuts import get_object_or_404

        with transaction.atomic():
            member = get_object_or_404(
                Membership.objects.select_for_update().filter(business=self.business), user_id=pk
            )
            user = member.user
            data = s.StaffUpdateSerializer(data=request.data, context={"user": user})
            data.is_valid(raise_exception=True)
            values = data.validated_data
            if user.pk == request.user.pk and (
                values.get("active") is False or values.get("role", member.role) != member.role
            ):
                raise ValidationError({"account": "You cannot disable or change your own role."})
            if "name" in values:
                user.first_name = values["name"]
            if "email" in values:
                user.email = values["email"]
            if "active" in values:
                user.is_active = values["active"]
            if "password" in values:
                user.set_password(values["password"])
            if "role" in values:
                member.role = values["role"]
                member.save(update_fields=["role"])
            user.save()
            if any(k in values for k in ("active", "role", "password")):
                Token.objects.filter(user=user).delete()
            record_activity(self.business, request.user, "staff.updated", user.pk)
        return Response(
            {
                "id": user.pk,
                "username": member.login_name,
                "name": user.first_name,
                "email": user.email,
                "role": member.role,
                "active": user.is_active,
            }
        )


class ActivityView(MemberView):
    permission_classes = [IsBusinessAdmin]

    def get(self, request):
        events = (
            date_filter(BusinessRepository(self.business).records(ActivityEvent), request)
            .select_related("user", "user__membership")
            .order_by("-id")[:500]
        )
        return Response(
            [
                {
                    "action": e.action,
                    "reference": e.reference,
                    "created_at": e.created_at,
                    "username": e.user.membership.login_name
                    if hasattr(e.user, "membership")
                    else e.user.username,
                }
                for e in events
            ]
        )
