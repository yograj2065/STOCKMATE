from decimal import Decimal
from django.test import SimpleTestCase

from .taxes import calculate_tax


class TaxCalculationTests(SimpleTestCase):
    def test_tax_uses_discounted_amount(self):
        self.assertEqual(calculate_tax(Decimal("1200"), Decimal("13")), Decimal("156.00"))

    def test_half_cent_rounds_up(self):
        self.assertEqual(calculate_tax(Decimal("0.50"), Decimal("1")), Decimal("0.01"))

    def test_zero_tax(self):
        self.assertEqual(calculate_tax(Decimal("1240"), Decimal("0")), Decimal("0.00"))
