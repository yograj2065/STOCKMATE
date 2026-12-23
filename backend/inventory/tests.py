import uuid
from decimal import Decimal
from datetime import timedelta
from unittest.mock import patch

from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase
from rest_framework.authtoken.models import Token
from django.utils import timezone
from django.test import TransactionTestCase, skipUnlessDBFeature

from .models import (
    Business,
    Membership,
    Inventory,
    Product,
    Supplier,
    Sale,
    Purchase,
    StockMovement,
)


class StockWorkflowTests(APITestCase):
    def setUp(self):
        User = get_user_model()
        self.business = Business.objects.create(name="Test shop", tax_rate=Decimal("13.00"))
        self.other = Business.objects.create(name="Other shop")
        self.admin = User.objects.create_user(username="admin", password="TestPass123!")
        self.staff = User.objects.create_user(username="cashier", password="TestPass123!")
        Membership.objects.create(user=self.admin, business=self.business, role="admin")
        Membership.objects.create(user=self.staff, business=self.business, role="staff")
        self.product = Product.objects.create(
            business=self.business, name="Rice", code="R01", price="100.00", cost="60.00"
        )
        Inventory.objects.create(product=self.product, quantity="10.000")
        self.foreign = Product.objects.create(
            business=self.other, name="Other", code="X01", price="1.00"
        )
        Inventory.objects.create(product=self.foreign)
        self.supplier = Supplier.objects.create(business=self.business, name="Supplier")
        self.client.force_authenticate(self.staff)

    def sale_payload(self, quantity="3.000", request_id=None):
        return {
            "request_id": str(request_id or uuid.uuid4()),
            "items": [{"product_id": self.product.id, "quantity": quantity}],
            "discount": "0.00",
        }

    def test_sale_updates_stock_and_calculates_tax(self):
        response = self.client.post("/api/sales/", self.sale_payload(), format="json")
        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual(Decimal(response.data["total"]), Decimal("339.00"))
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock, Decimal("7.000"))
        self.assertEqual(StockMovement.objects.get(kind="sale").quantity_change, Decimal("-3.000"))

    def test_retry_is_idempotent(self):
        payload = self.sale_payload()
        first = self.client.post("/api/sales/", payload, format="json")
        second = self.client.post("/api/sales/", payload, format="json")
        self.assertEqual(first.data["id"], second.data["id"])
        self.assertEqual(Sale.objects.count(), 1)
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock, Decimal("7.000"))

    def test_reused_request_id_with_different_data_is_rejected(self):
        payload = self.sale_payload()
        self.client.post("/api/sales/", payload, format="json")
        payload["items"][0]["quantity"] = "2.000"
        response = self.client.post("/api/sales/", payload, format="json")
        self.assertEqual(response.status_code, 400)
        self.assertEqual(Sale.objects.count(), 1)

    def test_insufficient_stock_does_not_change_records(self):
        response = self.client.post("/api/sales/", self.sale_payload("11.000"), format="json")
        self.assertEqual(response.status_code, 400)
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock, Decimal("10.000"))
        self.assertFalse(Sale.objects.exists())
        self.assertFalse(StockMovement.objects.exists())

    def test_proposal_billing_example(self):
        products = []
        for name, code, price in [("Rice", "R", "100"), ("Oil", "O", "250"), ("Soap", "S", "80")]:
            p = Product.objects.create(business=self.business, name=name, code=code, price=price)
            Inventory.objects.create(product=p, quantity=10)
            products.append(p)
        self.business.tax_rate = 0
        self.business.save()
        response = self.client.post(
            "/api/sales/",
            {
                "request_id": str(uuid.uuid4()),
                "discount": "40",
                "items": [{"product_id": p.pk, "quantity": q} for p, q in zip(products, [5, 2, 3])],
            },
            format="json",
        )
        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual(Decimal(response.data["subtotal"]), Decimal("1240"))
        self.assertEqual(Decimal(response.data["total"]), Decimal("1200"))

    def test_cashier_only_sees_own_sales_and_no_cost(self):
        sale = self.client.post("/api/sales/", self.sale_payload(), format="json")
        other_staff = get_user_model().objects.create_user(username="another")
        Membership.objects.create(user=other_staff, business=self.business, role="staff")
        self.client.force_authenticate(other_staff)
        self.assertEqual(self.client.get("/api/sales/").data, [])
        self.assertEqual(self.client.get(f"/api/sales/{sale.data['id']}/").status_code, 404)
        self.assertNotIn("cost", self.client.get("/api/products/").data[0])

    def test_csv_export_is_admin_only(self):
        self.assertEqual(self.client.get("/api/reports/export/sales/").status_code, 403)
        self.client.force_authenticate(self.admin)
        self.client.post("/api/sales/", self.sale_payload(), format="json")
        response = self.client.get("/api/reports/export/sales/")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"INV-000001", b"".join(response.streaming_content))

    def test_business_isolation(self):
        response = self.client.get("/api/products/")
        self.assertNotIn(self.foreign.id, [p["id"] for p in response.data])
        payload = self.sale_payload()
        payload["items"][0]["product_id"] = self.foreign.id
        self.assertEqual(self.client.post("/api/sales/", payload, format="json").status_code, 400)

    def test_staff_cannot_receive_purchase(self):
        payload = {
            "request_id": str(uuid.uuid4()),
            "supplier_id": self.supplier.id,
            "items": [{"product_id": self.product.id, "quantity": "5", "unit_cost": "60"}],
        }
        self.assertEqual(
            self.client.post("/api/purchases/", payload, format="json").status_code, 403
        )

    def test_admin_receipt_updates_stock_once(self):
        self.client.force_authenticate(self.admin)
        payload = {
            "request_id": str(uuid.uuid4()),
            "supplier_id": self.supplier.id,
            "items": [{"product_id": self.product.id, "quantity": "5", "unit_cost": "60"}],
        }
        self.assertEqual(
            self.client.post("/api/purchases/", payload, format="json").status_code, 201
        )
        self.assertEqual(
            self.client.post("/api/purchases/", payload, format="json").status_code, 201
        )
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock, Decimal("15.000"))
        self.assertEqual(Purchase.objects.count(), 1)

    def test_unauthenticated_access_is_denied(self):
        self.client.force_authenticate(user=None)
        self.assertEqual(self.client.get("/api/products/").status_code, 401)

    def test_pending_sale_can_be_settled_without_changing_stock(self):
        payload = self.sale_payload()
        payload["payment_status"] = "pending"
        sale = self.client.post("/api/sales/", payload, format="json")
        self.assertEqual(sale.status_code, 201)
        url = f"/api/sales/{sale.data['id']}/settle/"
        for _ in range(2):
            response = self.client.post(url, {"payment_method": "card"}, format="json")
            self.assertEqual(response.status_code, 200, response.data)
            self.assertEqual(response.data["payment_status"], "paid")
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock, Decimal("7.000"))
        self.assertEqual(StockMovement.objects.count(), 1)
        self.assertEqual(
            self.client.post(url, {"payment_method": "cash"}, format="json").status_code, 400
        )

    def test_settlement_is_scoped_to_business(self):
        payload = self.sale_payload()
        payload["payment_status"] = "pending"
        sale = self.client.post("/api/sales/", payload, format="json")
        other_user = get_user_model().objects.create_user(username="other", password="TestPass123!")
        Membership.objects.create(user=other_user, business=self.other)
        self.client.force_authenticate(other_user)
        response = self.client.post(
            f"/api/sales/{sale.data['id']}/settle/", {"payment_method": "cash"}, format="json"
        )
        self.assertEqual(response.status_code, 404)

    def test_percentage_discount_and_tax(self):
        payload = self.sale_payload("2")
        payload.update(discount="10.00", discount_type="percent")
        response = self.client.post("/api/sales/", payload, format="json")
        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual(Decimal(response.data["discount"]), Decimal("20.00"))
        self.assertEqual(Decimal(response.data["tax"]), Decimal("23.40"))
        self.assertEqual(Decimal(response.data["total"]), Decimal("203.40"))
        payload.update(request_id=str(uuid.uuid4()), discount="101")
        self.assertEqual(self.client.post("/api/sales/", payload, format="json").status_code, 400)

    def test_reports_and_request_status(self):
        payload = self.sale_payload("3")
        sale = self.client.post("/api/sales/", payload, format="json")
        status = self.client.get(
            "/api/sales/request-status/", {"request_id": payload["request_id"]}
        )
        self.assertTrue(status.data["found"])
        self.assertEqual(status.data["sale"]["id"], sale.data["id"])
        self.client.force_authenticate(self.admin)
        inventory = self.client.get("/api/reports/inventory/")
        self.assertEqual(inventory.status_code, 200)
        self.assertEqual(Decimal(inventory.data[0]["current_stock"]), Decimal("7"))
        self.assertEqual(Decimal(inventory.data[0]["sold"]), Decimal("3"))
        products = self.client.get("/api/reports/products/")
        self.assertEqual(Decimal(products.data[0]["gross"]), Decimal("300"))
        future = self.client.get("/api/reports/products/", {"start": "2099-01-01"})
        self.assertEqual(future.data, [])

    def test_invoice_pdf_uses_saved_details(self):
        sale = self.client.post("/api/sales/", self.sale_payload(), format="json")
        self.business.name = "Renamed"
        self.business.save()
        response = self.client.get(f"/api/sales/{sale.data['id']}/invoice-pdf/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "application/pdf")
        self.assertTrue(response.content.startswith(b"%PDF"))
        printable = self.client.get(f"/api/sales/{sale.data['id']}/invoice-print/")
        self.assertEqual(printable.status_code, 200)
        self.assertContains(printable, "Test shop")
        self.assertNotContains(printable, "Renamed")
        self.assertEqual(sale.data["invoice_details"]["business_name"], "Test shop")

    def test_registration_creates_scoped_admin(self):
        self.client.force_authenticate(user=None)
        response = self.client.post(
            "/api/register/",
            {
                "business_name": "New shop",
                "username": "newowner",
                "name": "Owner",
                "password": "StrongNewPass!927",
            },
            format="json",
        )
        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual(response.data["user"]["role"], "admin")
        self.assertNotEqual(response.data["user"]["business"]["id"], self.business.id)

    def test_expired_token_is_rejected(self):
        token = Token.objects.create(user=self.staff)
        Token.objects.filter(pk=token.pk).update(created=timezone.now() - timedelta(days=2))
        self.client.force_authenticate(user=None)
        self.client.credentials(HTTP_AUTHORIZATION="Token " + token.key)
        self.assertEqual(self.client.get("/api/products/").status_code, 401)

    def test_admin_can_disable_staff_but_cannot_disable_self(self):
        self.client.force_authenticate(self.admin)
        self.assertEqual(
            self.client.patch(
                f"/api/staff/{self.admin.pk}/", {"active": False}, format="json"
            ).status_code,
            400,
        )
        self.assertEqual(
            self.client.patch(
                f"/api/staff/{self.staff.pk}/", {"active": False}, format="json"
            ).status_code,
            200,
        )
        self.staff.refresh_from_db()
        self.assertFalse(self.staff.is_active)

    def test_failed_movement_rolls_back_sale_and_balance(self):
        from .services import confirm_sale

        data = {
            "request_id": uuid.uuid4(),
            "items": [{"product_id": self.product.pk, "quantity": Decimal("2")}],
            "discount": Decimal("0"),
            "payment_method": "cash",
            "payment_status": "paid",
        }
        with patch(
            "inventory.services.StockMovement.objects.create",
            side_effect=RuntimeError("test failure"),
        ):
            with self.assertRaises(RuntimeError):
                confirm_sale(self.business.pk, self.staff, data)
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock, Decimal("10"))
        self.assertFalse(Sale.objects.exists())

    def test_purchase_payment_is_recorded_and_settled(self):
        self.client.force_authenticate(self.admin)
        response = self.client.post(
            "/api/purchases/",
            {
                "request_id": str(uuid.uuid4()),
                "supplier_id": self.supplier.pk,
                "items": [{"product_id": self.product.pk, "quantity": "2", "unit_cost": "60"}],
                "payment_status": "pending",
                "payment_method": "cash",
            },
            format="json",
        )
        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual(response.data["payment_status"], "pending")
        settled = self.client.post(
            f"/api/purchases/{response.data['id']}/settle/",
            {"payment_method": "card"},
            format="json",
        )
        self.assertEqual(settled.status_code, 200, settled.data)
        self.assertEqual(settled.data["payment_status"], "paid")
        self.assertEqual(settled.data["payment_method"], "card")


class ConcurrentSaleTests(TransactionTestCase):
    @skipUnlessDBFeature("has_select_for_update")
    def test_only_one_sale_of_last_unit_commits(self):
        from concurrent.futures import ThreadPoolExecutor
        from threading import Barrier
        from django.db import close_old_connections
        from rest_framework.exceptions import ValidationError
        from .services import confirm_sale

        business = Business.objects.create(name="Concurrent shop")
        user = get_user_model().objects.create_user(username="race")
        product = Product.objects.create(business=business, name="Last item", code="LAST", price=10)
        Inventory.objects.create(product=product, quantity=1)
        barrier = Barrier(2)

        def sell(_):
            close_old_connections()
            try:
                barrier.wait(timeout=10)
                confirm_sale(
                    business.pk,
                    user,
                    {
                        "request_id": uuid.uuid4(),
                        "items": [{"product_id": product.pk, "quantity": Decimal("1")}],
                        "discount": Decimal("0"),
                        "payment_method": "cash",
                        "payment_status": "paid",
                    },
                )
                return True
            except ValidationError:
                return False
            finally:
                close_old_connections()

        with ThreadPoolExecutor(max_workers=2) as executor:
            results = list(executor.map(sell, range(2)))
        self.assertEqual(sum(results), 1)
        self.assertEqual(Sale.objects.filter(business=business).count(), 1)
        self.assertEqual(Inventory.objects.get(product=product).quantity, 0)
