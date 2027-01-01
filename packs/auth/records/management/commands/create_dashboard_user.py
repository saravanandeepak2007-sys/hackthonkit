from getpass import getpass

from django.contrib.auth import get_user_model, password_validation
from django.contrib.auth.models import Permission
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction


class Command(BaseCommand):
    help = "Create a non-staff dashboard account. Never updates an existing user."

    def add_arguments(self, parser):
        parser.add_argument("username")
        parser.add_argument("--read-only", action="store_true")

    def handle(self, username, read_only, **options):
        password = getpass("New password: ")
        if not password or getpass("Confirm password: ") != password:
            raise CommandError("Passwords must match and cannot be blank")
        provision(username, password, read_only=read_only)
        self.stdout.write("Dashboard user created")


@transaction.atomic
def provision(username, password, *, read_only=False):
    """Create one non-staff account with explicit item permissions. No upsert."""
    user = get_user_model()(username=username)
    user.set_password(password)
    try:
        user.full_clean()
        password_validation.validate_password(password, user)
    except ValidationError as exc:
        raise CommandError(" ".join(exc.messages)) from None
    user.save(force_insert=True)
    actions = ["view"] if read_only else ["view", "add", "change", "delete"]
    permissions = Permission.objects.filter(
        content_type__app_label="records", codename__in=[f"{action}_item" for action in actions]
    )
    if permissions.count() != len(actions):
        raise CommandError("Run migrations before provisioning accounts")
    user.user_permissions.set(permissions)
    return user
