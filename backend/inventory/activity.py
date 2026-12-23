from .models import ActivityEvent


def record_activity(business, user, action, reference=""):
    return ActivityEvent.objects.create(
        business=business, user=user, action=action, reference=str(reference)[:100]
    )
