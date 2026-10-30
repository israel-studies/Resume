"""
Hashes an Application CV snapshot so evaluations can be traced to exact text.
"""

import hashlib


def snapshot_content_hash(text):
    return hashlib.sha256((text or "").encode("utf-8")).hexdigest()
