"""
WSGI config for config project.

Exposes the WSGI callable as ``application`` and ``app`` (for Vercel Python).
"""

import os
from pathlib import Path

from django.core.wsgi import get_wsgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')

application = get_wsgi_application()


def _bootstrap_vercel_db():
    """Initialize persistent production database on Vercel cold starts (zero demo users)."""
    from django.conf import settings
    from django.core.management import call_command
    from config.blob_db import is_blob_db_enabled, pull_db

    if not getattr(settings, 'IS_VERCEL', False):
        return

    if is_blob_db_enabled():
        pull_db()
        return

    if getattr(settings, 'USES_EXTERNAL_DB', False):
        try:
            call_command('migrate', interactive=False, verbosity=0)
            from notifications.models import NotificationSettings
            from statuses.services import ensure_default_templates
            NotificationSettings.get_settings()
            ensure_default_templates()
        except Exception:
            pass
        return

    db_path = Path(settings.DATABASES['default']['NAME'])
    if not db_path.exists() or db_path.stat().st_size == 0:
        db_path.parent.mkdir(parents=True, exist_ok=True)
        call_command('migrate', interactive=False, verbosity=0)
        from notifications.models import NotificationSettings
        from statuses.services import ensure_default_templates
        NotificationSettings.get_settings()
        ensure_default_templates()


_bootstrap_vercel_db()

# Vercel @vercel/python looks for a top-level WSGI callable named ``app``.
app = application
