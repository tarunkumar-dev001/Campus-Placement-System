import os

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.files.storage import default_storage
from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError
from django.db import connection, transaction

from core.models import StudentProfile
from .seed_demo_data import PUBLIC_DEMO_USERNAMES


User = get_user_model()

class Command(BaseCommand):
    help = "Delete only public demo accounts and uploaded resumes, then reseed the demo."

    def add_arguments(self, parser):
        parser.add_argument("--confirm", default="")

    def handle(self, *args, **options):
        if not settings.PUBLIC_DEMO_MODE or settings.DEBUG:
            raise CommandError(
                "This command is only available with PUBLIC_DEMO_MODE=true and DEBUG=false."
            )
        if connection.vendor != "postgresql":
            raise CommandError("The public demo reset requires its PostgreSQL database.")
        if os.environ.get("PUBLIC_DEMO_RESET_ENABLED") != "true":
            raise CommandError("PUBLIC_DEMO_RESET_ENABLED must be true for this run.")
        if options["confirm"] != "RESET_PUBLIC_DEMO":
            raise CommandError("Pass --confirm RESET_PUBLIC_DEMO to proceed.")

        unexpected_usernames = list(
            User.objects.exclude(username__in=PUBLIC_DEMO_USERNAMES)
            .order_by("username")
            .values_list("username", flat=True)
        )
        if unexpected_usernames:
            raise CommandError(
                "Reset stopped because the database contains non-demo accounts: "
                + ", ".join(unexpected_usernames)
            )

        resume_names = list(
            StudentProfile.objects.filter(user__username__in=PUBLIC_DEMO_USERNAMES)
            .filter(resume__isnull=False)
            .exclude(resume="")
            .values_list("resume", flat=True)
        )
        with transaction.atomic():
            User.objects.filter(username__in=PUBLIC_DEMO_USERNAMES).delete()
            call_command("seed_demo_data", public_demo=True)
            for resume_name in resume_names:
                transaction.on_commit(
                    lambda name=resume_name: default_storage.delete(name)
                )

        self.stdout.write(self.style.SUCCESS("The public demo was reset and reseeded."))
