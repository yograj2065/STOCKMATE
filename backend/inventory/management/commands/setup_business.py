from getpass import getpass
from uuid import uuid4

from django.contrib.auth import get_user_model, password_validation
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from inventory.models import Business, Membership


class Command(BaseCommand):
    help = "Create a business and its first administrator interactively."

    def handle(self, *args, **options):
        User = get_user_model()
        name = input("Business name: ").strip()
        username = input("Administrator username: ").strip()
        display_name = input("Administrator name: ").strip()
        if (
            not name
            or len(name) > 160
            or not username
            or len(username) > 150
            or len(display_name) > 150
        ):
            raise CommandError("Enter a valid business name and username.")
        user = User(username=username, first_name=display_name)
        try:
            user.full_clean(exclude=["password"], validate_unique=False)
            password = getpass("Administrator password: ")
            if password != getpass("Confirm password: "):
                raise CommandError("Passwords do not match.")
            password_validation.validate_password(password, user)
        except ValidationError as exc:
            raise CommandError("; ".join(exc.messages)) from exc
        with transaction.atomic():
            business = Business.objects.create(name=name)
            user.username = f"sm_{uuid4().hex}"
            user.set_password(password)
            user.save()
            Membership.objects.create(
                user=user, business=business, login_name=username, role=Membership.Role.ADMIN
            )
        self.stdout.write(
            self.style.SUCCESS(
                f"Business and administrator created. Business code: {business.code}"
            )
        )
