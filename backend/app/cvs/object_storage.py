"""
Stores original CV files. PostgreSQL remains the source of truth for the current CV.
"""

import logging
from uuid import uuid4

from flask import current_app

logger = logging.getLogger(__name__)


class ObjectStorageError(Exception):
    """Raised when a CV file cannot be stored or deleted."""


class InMemoryObjectStorage:
    """Test double that keeps CV objects in process memory."""

    def __init__(self):
        self.objects = {}
        self.fail_delete_paths = set()

    def put(self, path, data, content_type):
        self.objects[path] = data
        return path

    def delete(self, path):
        if path in self.fail_delete_paths:
            raise ObjectStorageError(f"forced delete failure for {path}")
        self.objects.pop(path, None)


class SupabaseObjectStorage:
    """Uploads and deletes original CV files in a private Supabase Storage bucket."""

    def __init__(self, url, service_role_key, bucket):
        from supabase import create_client

        self._client = create_client(url, service_role_key)
        self._bucket = bucket

    def put(self, path, data, content_type):
        try:
            self._client.storage.from_(self._bucket).upload(
                path,
                data,
                {"content-type": content_type or "application/octet-stream", "upsert": "true"},
            )
        except Exception as exc:
            raise ObjectStorageError(str(exc)) from exc
        return path

    def delete(self, path):
        try:
            self._client.storage.from_(self._bucket).remove([path])
        except Exception as exc:
            raise ObjectStorageError(str(exc)) from exc


def get_cv_storage():
    storage = current_app.config.get("CV_OBJECT_STORAGE")
    if storage is not None:
        return storage
    url = current_app.config.get("SUPABASE_URL")
    key = current_app.config.get("SUPABASE_SERVICE_ROLE_KEY")
    bucket = current_app.config.get("SUPABASE_RESUMES_BUCKET") or "resumes"
    if not url or not key:
        raise ObjectStorageError("Supabase Storage is not configured")
    return SupabaseObjectStorage(url, key, bucket)


def new_storage_path(owner_user_id, filename):
    suffix = (filename or "cv").split("/")[-1].split("\\")[-1] or "cv"
    return f"{owner_user_id}/{uuid4().hex}_{suffix}"


def best_effort_delete(path):
    if not path:
        return
    try:
        get_cv_storage().delete(path)
    except Exception:
        logger.exception("Failed to delete CV storage object %s", path)
