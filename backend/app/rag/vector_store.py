"""
Stores and retrieves Application-snapshot chunks separately from relational rows.
"""

import math

from flask import current_app


def _cosine(left, right):
    if not left or not right:
        return 0.0
    dot = sum(a * b for a, b in zip(left, right))
    left_norm = math.sqrt(sum(a * a for a in left)) or 1.0
    right_norm = math.sqrt(sum(b * b for b in right)) or 1.0
    return dot / (left_norm * right_norm)


def pgvector_text(embedding):
    """Serialize a numeric sequence to pgvector text so SQL can CAST it as vector."""
    return "[" + ",".join(repr(float(value)) for value in embedding) + "]"


class InMemoryVectorStore:
    """Test double that keeps snapshot-versioned chunks in process memory."""

    def __init__(self):
        self.chunks = []

    def replace_application_chunks(self, application_id, job_id, snapshot_version, content_hash, records):
        self.chunks = [
            chunk
            for chunk in self.chunks
            if not (
                chunk["application_id"] == application_id
                and chunk["snapshot_version"] == snapshot_version
            )
        ]
        for index, record in enumerate(records):
            self.chunks.append(
                {
                    "application_id": application_id,
                    "job_id": job_id,
                    "snapshot_version": snapshot_version,
                    "chunk_index": index,
                    "chunk_text": record["chunk_text"],
                    "content_hash": content_hash,
                    "embedding": record["embedding"],
                }
            )

    def has_chunks(self, application_id, snapshot_version, content_hash):
        return any(
            chunk["application_id"] == application_id
            and chunk["snapshot_version"] == snapshot_version
            and chunk["content_hash"] == content_hash
            for chunk in self.chunks
        )

    def query(self, application_id, snapshot_version, query_embedding, top_k=5):
        scored = []
        for chunk in self.chunks:
            if (
                chunk["application_id"] != application_id
                or chunk["snapshot_version"] != snapshot_version
            ):
                continue
            scored.append(
                {
                    "chunk_text": chunk["chunk_text"],
                    "chunk_index": chunk["chunk_index"],
                    "snapshot_version": chunk["snapshot_version"],
                    "score": _cosine(query_embedding, chunk["embedding"]),
                }
            )
        scored.sort(key=lambda item: item["score"], reverse=True)
        return scored[:top_k]


class PgVectorStore:
    """Persists snapshot-versioned embeddings in Supabase PostgreSQL + pgvector."""

    def replace_application_chunks(self, application_id, job_id, snapshot_version, content_hash, records):
        from sqlalchemy import text

        from backend.app.extensions import db

        db.session.execute(
            text(
                """
                DELETE FROM cv_embedding_chunks
                WHERE application_id = :application_id
                  AND snapshot_version = :snapshot_version
                """
            ),
            {"application_id": application_id, "snapshot_version": snapshot_version},
        )
        for index, record in enumerate(records):
            db.session.execute(
                text(
                    """
                    INSERT INTO cv_embedding_chunks (
                        application_id, job_id, snapshot_version, chunk_index,
                        chunk_text, content_hash, embedding, created_at
                    ) VALUES (
                        :application_id, :job_id, :snapshot_version, :chunk_index,
                        :chunk_text, :content_hash, CAST(:embedding AS vector),
                        CURRENT_TIMESTAMP
                    )
                    """
                ),
                {
                    "application_id": application_id,
                    "job_id": job_id,
                    "snapshot_version": snapshot_version,
                    "chunk_index": index,
                    "chunk_text": record["chunk_text"],
                    "content_hash": content_hash,
                    "embedding": pgvector_text(record["embedding"]),
                },
            )
        db.session.commit()

    def has_chunks(self, application_id, snapshot_version, content_hash):
        from sqlalchemy import text

        from backend.app.extensions import db

        row = db.session.execute(
            text(
                """
                SELECT 1 FROM cv_embedding_chunks
                WHERE application_id = :application_id
                  AND snapshot_version = :snapshot_version
                  AND content_hash = :content_hash
                LIMIT 1
                """
            ),
            {
                "application_id": application_id,
                "snapshot_version": snapshot_version,
                "content_hash": content_hash,
            },
        ).first()
        return row is not None

    def query(self, application_id, snapshot_version, query_embedding, top_k=5):
        from sqlalchemy import text

        from backend.app.extensions import db

        rows = db.session.execute(
            text(
                """
                SELECT chunk_text, chunk_index, snapshot_version,
                       1 - (embedding <=> CAST(:query_embedding AS vector)) AS score
                FROM cv_embedding_chunks
                WHERE application_id = :application_id
                  AND snapshot_version = :snapshot_version
                ORDER BY embedding <=> CAST(:query_embedding AS vector)
                LIMIT :top_k
                """
            ),
            {
                "application_id": application_id,
                "snapshot_version": snapshot_version,
                "query_embedding": pgvector_text(query_embedding),
                "top_k": top_k,
            },
        ).mappings()
        return [dict(row) for row in rows]


def get_vector_store():
    store = current_app.config.get("CV_VECTOR_STORE")
    if store is not None:
        return store
    return PgVectorStore()
