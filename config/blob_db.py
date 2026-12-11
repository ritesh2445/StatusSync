"""Persistent SQLite storage backed by Private Vercel Blob Storage.

Synchronizes the SQLite database file (/tmp/statussync.sqlite3) with a private
Vercel Blob object (`db/statussync.sqlite3`) using ETag checks on read and
automatic atomic uploads whenever the database file changes.
"""

import hashlib
import os
import threading
from pathlib import Path

from django.conf import settings
from django.core.management import call_command
from django.db import connections

BLOB_PATHNAME = 'db/statussync.sqlite3'
_LOCK = threading.Lock()
_LAST_ETAG = None
_INITIALIZED = False
_MIGRATED = False


def is_blob_db_enabled():
    return (
        getattr(settings, 'IS_VERCEL', False)
        and not getattr(settings, 'USES_EXTERNAL_DB', False)
        and bool(os.environ.get('BLOB_READ_WRITE_TOKEN'))
    )


def _db_path() -> Path:
    return Path(settings.DATABASES['default']['NAME'])


def _file_sha256(path: Path) -> str:
    if not path.exists():
        return ''
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _blob_client():
    from vercel.blob import sync as blob
    return blob


def pull_db(force: bool = False):
    """Ensure /tmp/statussync.sqlite3 matches the latest Private Vercel Blob state."""
    global _LAST_ETAG, _INITIALIZED, _MIGRATED
    if not is_blob_db_enabled():
        return

    with _LOCK:
        from vercel.blob import BlobNotFoundError

        blob = _blob_client()
        db_file = _db_path()
        db_file.parent.mkdir(parents=True, exist_ok=True)

        remote_etag = None
        remote_exists = False
        try:
            meta = blob.head_blob(BLOB_PATHNAME)
            remote_etag = getattr(meta, 'etag', None) or str(getattr(meta, 'uploaded_at', ''))
            remote_exists = True
        except BlobNotFoundError:
            remote_exists = False

        if remote_exists:
            if not force and _INITIALIZED and db_file.exists() and remote_etag and remote_etag == _LAST_ETAG:
                return
            result = blob.get_blob(BLOB_PATHNAME, access='private')
            connections.close_all()
            tmp_file = db_file.with_suffix('.sqlite3.tmp')
            tmp_file.write_bytes(result.body)
            os.replace(tmp_file, db_file)
            _LAST_ETAG = remote_etag
            _INITIALIZED = True
            if not _MIGRATED:
                before_mig = _file_sha256(db_file)
                call_command('migrate', interactive=False, verbosity=0)
                connections.close_all()
                _MIGRATED = True
                if _file_sha256(db_file) != before_mig:
                    _upload_locked(blob, db_file)
            return

        # First-ever initialization: create clean production schema (zero demo users)
        if not db_file.exists() or db_file.stat().st_size == 0:
            connections.close_all()
            call_command('migrate', interactive=False, verbosity=0)
            from notifications.models import NotificationSettings
            from statuses.services import ensure_default_templates
            NotificationSettings.get_settings()
            ensure_default_templates()
            connections.close_all()
            _upload_locked(blob, db_file)
            _INITIALIZED = True
            _MIGRATED = True


def _upload_locked(blob, db_file: Path):
    global _LAST_ETAG
    if not db_file.exists() or db_file.stat().st_size == 0:
        return
    data = db_file.read_bytes()
    uploaded = blob.put_blob(
        BLOB_PATHNAME,
        data,
        access='private',
        content_length=len(data),
        content_type='application/x-sqlite3',
        add_random_suffix=False,
        allow_overwrite=True,
        cache_control_max_age=0,
    )
    _LAST_ETAG = getattr(uploaded, 'etag', None) or _LAST_ETAG


def push_db():
    """Flush SQLite connections and upload the updated database file to Private Vercel Blob."""
    if not is_blob_db_enabled():
        return
    with _LOCK:
        connections.close_all()
        blob = _blob_client()
        _upload_locked(blob, _db_path())


class VercelBlobSQLiteMiddleware:
    """Syncs SQLite from/to Private Vercel Blob on each dynamic request."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        path = request.path
        if (
            not is_blob_db_enabled()
            or path.startswith('/static/')
            or path == '/favicon.ico'
        ):
            return self.get_response(request)

        pull_db()
        db_file = _db_path()
        before_hash = _file_sha256(db_file)

        response = self.get_response(request)

        connections.close_all()
        after_hash = _file_sha256(db_file)
        if after_hash and after_hash != before_hash:
            push_db()

        return response
