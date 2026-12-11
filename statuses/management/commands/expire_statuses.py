from django.core.management.base import BaseCommand
from statuses.services import expire_overdue_statuses


class Command(BaseCommand):
    help = 'Expire all overdue active StatusUpdate records.'

    def handle(self, *args, **options):
        count = expire_overdue_statuses()
        self.stdout.write(self.style.SUCCESS(f'Expired {count} overdue status(es).'))
