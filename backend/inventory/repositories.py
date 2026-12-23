class BusinessRepository:
    """Build a queryset restricted to one authenticated business."""

    def __init__(self, business):
        self.business = business

    def records(self, model):
        return model.objects.filter(business=self.business)
