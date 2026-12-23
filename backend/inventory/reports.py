import csv
from decimal import Decimal

from django.http import StreamingHttpResponse
from rest_framework.exceptions import NotFound

from .models import Purchase, Sale


class Echo:
    def write(self, value):
        return value


def safe_cell(value):
    text = str(value if value is not None else "")
    if text.startswith(("=", "+", "-", "@", "\t", "\r")) and not isinstance(
        value, (int, float, Decimal)
    ):
        return "'" + text
    return text


def export_report(request, business, kind):
    from .views import date_filter, InventoryReportView, ProductSalesReportView

    if kind == "sales":
        fields = [
            "invoice_number",
            "created_at",
            "subtotal",
            "discount",
            "tax",
            "total",
            "payment_method",
            "payment_status",
        ]
        rows = (
            date_filter(Sale.objects.filter(business=business), request)
            .order_by("-id")
            .values_list(*fields)
            .iterator()
        )
    elif kind == "purchases":
        fields = [
            "id",
            "created_at",
            "supplier__name",
            "total",
            "payment__method",
            "payment__status",
        ]
        rows = (
            date_filter(Purchase.objects.filter(business=business), request)
            .order_by("-id")
            .values_list(*fields)
            .iterator()
        )
    elif kind in ("inventory", "products"):
        view = InventoryReportView() if kind == "inventory" else ProductSalesReportView()
        view.request = request
        data = view.get(request).data
        fields = (
            [
                "id",
                "name",
                "code",
                "unit",
                "current_stock",
                "minimum_stock",
                "low_stock",
                "purchased",
                "sold",
                "adjusted",
            ]
            if kind == "inventory"
            else ["product_id", "name", "quantity", "gross"]
        )
        rows = ([row.get(field) for field in fields] for row in data)
    else:
        raise NotFound("Unknown report.")
    writer = csv.writer(Echo())

    def generate():
        yield writer.writerow(fields)
        for row in rows:
            yield writer.writerow([safe_cell(value) for value in row])

    response = StreamingHttpResponse(generate(), content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = f'attachment; filename="stockmate-{kind}.csv"'
    return response
