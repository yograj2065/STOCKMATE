from io import BytesIO
import base64
from xml.sax.saxutils import escape
from django.utils import timezone

from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image


def invoice_pdf(sale):
    output = BytesIO()
    doc = SimpleDocTemplate(
        output, title=sale.invoice_number, rightMargin=20 * mm, leftMargin=20 * mm
    )
    styles = getSampleStyleSheet()

    def text(value, style="Normal"):
        return Paragraph(escape(str(value)), styles[style])

    business = sale.business
    details = sale.invoice_details or {}
    currency = details.get("currency", business.currency)
    customer = details.get("customer_name", sale.customer.name if sale.customer else "")
    content = []
    if details.get("logo_data"):
        image = Image(BytesIO(base64.b64decode(details["logo_data"].split(",", 1)[1])))
        image._restrictSize(35 * mm, 20 * mm)
        content.extend([image, Spacer(1, 3 * mm)])
    content.extend(
        [
            text(details.get("business_name", business.name), "Title"),
            text(details.get("address", business.address)),
            text(details.get("phone", business.phone)),
            Spacer(1, 8 * mm),
            text("Invoice " + sale.invoice_number, "Heading2"),
            text("Date: " + timezone.localtime(sale.created_at).strftime("%d %b %Y")),
            text("Customer: " + (customer or "Walk-in")),
            Spacer(1, 6 * mm),
        ]
    )
    rows = [["Product", "Qty", "Unit price", "Amount"]]
    for item in sale.items.all():
        rows.append(
            [text(item.product_name), str(item.quantity), str(item.unit_price), str(item.subtotal)]
        )
    table = Table(rows, colWidths=[75 * mm, 23 * mm, 32 * mm, 32 * mm], repeatRows=1, hAlign="LEFT")
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#dcece4")),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.lightgrey),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
                ("TOPPADDING", (0, 0), (-1, -1), 7),
            ]
        )
    )
    content.extend([table, Spacer(1, 6 * mm)])
    for label, amount in [
        ("Subtotal", sale.subtotal),
        ("Discount", sale.discount),
        ("Tax", sale.tax),
        ("Total", sale.total),
    ]:
        content.append(text(f"{label}: {currency} {amount:.2f}"))
    content.append(text(f"Payment: {sale.payment_method} / {sale.payment_status}"))
    if details.get("footer"):
        content.extend([Spacer(1, 4 * mm), text(details["footer"])])
    doc.build(content)
    return output.getvalue()
