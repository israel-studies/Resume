"""
Stores original CV files and Application-owned snapshot copies,
and mints short-lived signed URLs for authorized Recruiter file access.
"""

import logging
from uuid import uuid4

from flask import current_app

logger = logging.getLogger(__name__)

SIGNED_URL_EXPIRES_IN = 300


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

    def copy(self, from_path, to_path):
        if from_path not in self.objects:
            raise ObjectStorageError(f"missing object {from_path}")
        self.objects[to_path] = self.objects[from_path]
        return to_path

    def delete(self, path):
        if path in self.fail_delete_paths:
            raise ObjectStorageError(f"forced delete failure for {path}")
        self.objects.pop(path, None)

    def create_signed_url(self, path, expires_in=SIGNED_URL_EXPIRES_IN):
        if path not in self.objects:
            raise ObjectStorageError(f"missing object {path}")
        token = uuid4().hex
        return f"https://signed.test/cv?token={token}&exp={expires_in}"


class SupabaseObjectStorage:
    """Uploads, copies, and deletes files in the private resumes Storage bucket."""

    def __init__(self, url, service_role_key, bucket):
        from supabase import create_client

        self._client = create_client(url, service_role_key)
        self._bucket = bucket

    def _raise(self, operation, path, exc, dest_path=None):
        extra = f" dest={dest_path}" if dest_path else ""
        logger.exception(
            "Storage %s failed bucket=%s path=%s%s",
            operation,
            self._bucket,
            path,
            extra,
        )
        raise ObjectStorageError(str(exc)) from exc

    def put(self, path, data, content_type):
        try:
            self._client.storage.from_(self._bucket).upload(
                path,
                data,
                {"content-type": content_type or "application/octet-stream", "upsert": "true"},
            )
        except Exception as exc:
            self._raise("put", path, exc)
        return path

    def copy(self, from_path, to_path):
        try:
            self._client.storage.from_(self._bucket).copy(from_path, to_path)
        except Exception as exc:
            self._raise("copy", from_path, exc, dest_path=to_path)
        return to_path

    def delete(self, path):
        try:
            self._client.storage.from_(self._bucket).remove([path])
        except Exception as exc:
            self._raise("delete", path, exc)

    def create_signed_url(self, path, expires_in=SIGNED_URL_EXPIRES_IN):
        try:
            result = self._client.storage.from_(self._bucket).create_signed_url(
                path, expires_in
            )
        except Exception as exc:
            self._raise("sign", path, exc)
        url = result.get("signedURL") or result.get("signedUrl")
        if not url:
            self._raise("sign", path, ObjectStorageError("signed URL was empty"))
        return url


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


def new_application_storage_path(application_id, filename):
    suffix = (filename or "cv").split("/")[-1].split("\\")[-1] or "cv"
    return f"applications/{application_id}/{uuid4().hex}_{suffix}"


def best_effort_delete(path):
    if not path:
        return
    try:
        get_cv_storage().delete(path)
    except Exception:
        logger.exception("Failed to delete CV storage object %s", path)
