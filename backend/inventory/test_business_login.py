from django.test import TestCase
from django.core.cache import cache
from rest_framework.test import APIClient

from .models import ActivityEvent, Inventory, Membership, Product, StockAlert


class BusinessLoginTests(TestCase):
    def setUp(self):
        cache.clear()
        self.client = APIClient()

    def register(self, name):
        return self.client.post(
            "/api/register/",
            {
                "business_name": name,
                "name": "Owner",
                "username": "owner",
                "password": "StrongPass!927",
            },
            format="json",
        )

    def test_business_codes_and_duplicate_usernames(self):
        first = self.register("Shop A")
        second = self.register("Shop B")
        self.assertEqual(first.status_code, 201)
        self.assertEqual(second.status_code, 201)
        a, b = first.data["user"]["business"]["code"], second.data["user"]["business"]["code"]
        self.assertGreaterEqual(int(a), 101)
        self.assertGreater(int(b), int(a))
        for code, name in ((a, "Shop A"), (b, "Shop B")):
            result = self.client.post(
                "/api/login/",
                {"business_code": code, "username": "owner", "password": "StrongPass!927"},
                format="json",
            )
            self.assertEqual(result.status_code, 200)
            self.assertEqual(result.data["user"]["business"]["name"], name)
        self.assertEqual(
            self.client.post(
                "/api/login/", {"username": "owner", "password": "StrongPass!927"}, format="json"
            ).status_code,
            400,
        )

    def test_staff_code_is_bound_to_admin_business(self):
        first = self.register("Shop A")
        second = self.register("Shop B")
        a, b = first.data["user"]["business"]["code"], second.data["user"]["business"]["code"]
        self.client.credentials(HTTP_AUTHORIZATION="Token " + first.data["token"])
        payload = {
            "business_code": b,
            "username": "ram",
            "password": "StrongPass!927",
            "role": "staff",
        }
        self.assertEqual(self.client.post("/api/staff/", payload, format="json").status_code, 400)
        del payload["business_code"]
        self.assertEqual(self.client.post("/api/staff/", payload, format="json").status_code, 201)
        self.assertEqual(self.client.post("/api/staff/", payload, format="json").status_code, 400)
        self.client.credentials(HTTP_AUTHORIZATION="Token " + second.data["token"])
        self.assertEqual(self.client.post("/api/staff/", payload, format="json").status_code, 201)
        self.assertEqual(Membership.objects.filter(login_name="ram").count(), 2)
        self.client.credentials()
        for code, name in ((a, "Shop A"), (b, "Shop B")):
            result = self.client.post(
                "/api/login/",
                {"business_code": code, "username": "ram", "password": "StrongPass!927"},
                format="json",
            )
            self.assertEqual(result.status_code, 200)
            self.assertEqual(result.data["user"]["business"]["name"], name)

    def test_stock_observer_and_activity_are_scoped(self):
        first = self.register("Shop A")
        second = self.register("Shop B")
        business = Membership.objects.get(user_id=first.data["user"]["id"]).business
        product = Product.objects.create(
            business=business, name="Rice", code="R", price=10, minimum_stock=5
        )
        balance = Inventory.objects.create(product=product, quantity=2)
        self.assertTrue(StockAlert.objects.get(product=product).active)
        balance.quantity = 10
        balance.save()
        self.assertFalse(StockAlert.objects.get(product=product).active)
        self.client.credentials(HTTP_AUTHORIZATION="Token " + second.data["token"])
        events = self.client.get("/api/activity/")
        self.assertEqual(events.status_code, 200)
        self.assertTrue(all(e["username"] == "owner" for e in events.data))
        self.assertFalse(
            ActivityEvent.objects.filter(
                business_id=second.data["user"]["business"]["id"], reference=str(product.pk)
            ).exists()
        )
