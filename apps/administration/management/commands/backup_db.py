from django.core.management.base import BaseCommand, CommandError

from apps.administration.backup import create_backup, prune
from apps.administration.models import AuditLog


class Command(BaseCommand):
    help = "Cree une sauvegarde PostgreSQL de LABCOM et supprime les anciennes."

    def add_arguments(self, parser):
        parser.add_argument("--keep-days", type=int, default=30)

    def handle(self, *args, **options):
        ok, msg = create_backup()
        if not ok:
            raise CommandError(msg)
        removed = prune(options["keep_days"])
        AuditLog.objects.create(username="(automatique)", action="Sauvegarde", model_name="Base de données", object_repr=msg)
        self.stdout.write(self.style.SUCCESS(f"Sauvegarde creee : {msg} ({removed} ancienne(s) supprimee(s))"))
