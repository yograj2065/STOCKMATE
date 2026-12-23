from decimal import Decimal


class FixedDiscount:
    def calculate(self, subtotal, value):
        return Decimal(value)


class PercentageDiscount:
    def calculate(self, subtotal, value):
        return subtotal * Decimal(value) / Decimal("100")


DISCOUNT_STRATEGIES = {"fixed": FixedDiscount(), "percent": PercentageDiscount()}


def calculate_discount(subtotal, value, kind="fixed"):
    return DISCOUNT_STRATEGIES[kind].calculate(subtotal, value)
