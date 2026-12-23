from decimal import Decimal, ROUND_HALF_UP


class PercentageTax:
    """Calculate tax on the amount remaining after the discount."""

    def calculate(self, taxable_amount, rate):
        return (Decimal(taxable_amount) * Decimal(rate) / Decimal("100")).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        )


def calculate_tax(taxable_amount, rate):
    return PercentageTax().calculate(taxable_amount, rate)
