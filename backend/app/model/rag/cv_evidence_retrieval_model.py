"""
Retrieves top-k CV evidence for one Application snapshot version.
"""

from backend.app.model.rag.cv_chunking_model import chunk_cv_text
from backend.app.model.rag.cv_embeddings_model import get_embedding_model
from backend.app.model.rag.cv_vector_store_model import get_vector_store


def index_application_snapshot(application, content_hash, snapshot_version=None, snapshot_text=None):
    version = application.snapshot_version if snapshot_version is None else snapshot_version
    text = application.submitted_cv_text if snapshot_text is None else snapshot_text
    store = get_vector_store()
    if store.has_chunks(application.id, version, content_hash):
        return
    chunks = chunk_cv_text(text)
    if not chunks:
        return
    embeddings = get_embedding_model().embed(chunks)
    store.replace_application_chunks(
        application.id,
        application.job_id,
        version,
        content_hash,
        [
            {"chunk_text": chunk, "embedding": embedding}
            for chunk, embedding in zip(chunks, embeddings)
        ],
    )


def retrieve_cv_evidence(application_id, snapshot_version, query_text, top_k=5):
    query_embedding = get_embedding_model().embed([query_text])[0]
    return get_vector_store().query(
        application_id, snapshot_version, query_embedding, top_k=top_k
    )
