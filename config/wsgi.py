"""
WSGI config for config project.

Exposes the WSGI callable as ``application`` and ``app`` (for Vercel Python).
"""

import os
import shutil
from pathlib import Path

from django.core.wsgi import get_wsgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')

application = get_wsgi_application()


def _bootstrap_vercel_db():
    """Initialize database on Vercel cold starts (Postgres via DATABASE_URL or writable /tmp SQLite)."""
    from django.conf import settings
    from django.core.management import call_command

    if not getattr(settings, 'IS_VERCEL', False):
        return

    if getattr(settings, 'USES_EXTERNAL_DB', False):
        try:
            from django.contrib.auth.models import User
            if User.objects.exists():
                return
        except Exception:
            call_command('migrate', interactive=False, verbosity=0)
        if os.environ.get('STATUSSYNC_SEED_DEMO', 'True').lower() in ('true', '1', 'yes'):
            call_command('seed_demo', verbosity=0)
        return

    db_path = Path(settings.DATABASES['default']['NAME'])
    if db_path.exists() and db_path.stat().st_size > 0:
        return

    db_path.parent.mkdir(parents=True, exist_ok=True)
    bundled_db = Path(settings.BASE_DIR) / 'db.sqlite3'
    if bundled_db.exists() and bundled_db.stat().st_size > 0:
        shutil.copy2(bundled_db, db_path)
        return

    call_command('migrate', interactive=False, verbosity=0)
    if os.environ.get('STATUSSYNC_SEED_DEMO', 'True').lower() in ('true', '1', 'yes'):
        call_command('seed_demo', verbosity=0)


_bootstrap_vercel_db()

# Vercel @vercel/python looks for a top-level WSGI callable named ``app``.
app = application
