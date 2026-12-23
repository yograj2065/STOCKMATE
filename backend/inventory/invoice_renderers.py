from django.template.loader import render_to_string

from .invoices import invoice_pdf


class PdfInvoiceRenderer:
    content_type = "application/pdf"

    def render(self, sale):
        return invoice_pdf(sale)


class PrintInvoiceRenderer:
    content_type = "text/html; charset=utf-8"

    def render(self, sale):
        return render_to_string(
            "inventory/invoice.html", {"sale": sale, "details": sale.invoice_details or {}}
        )


def invoice_renderer(kind):
    return {"pdf": PdfInvoiceRenderer, "print": PrintInvoiceRenderer}[kind]()
