"""
Catches PgVectorStore SQL binding so query embeddings are pgvector vectors, not float arrays.
This is unit coverage of the bind/cast, not live PostgreSQL <=> verification.
"""

from backend.app.extensions import db
from backend.app.model.rag.cv_vector_store_model import PgVectorStore


class _EmptyMappings:
    def mappings(self):
        return []


def test_pgvector_query_binds_embedding_as_cast_vector_text_not_float_array(app, monkeypatch):
    captured = {}

    def fake_execute(statement, params=None):
        captured["sql"] = str(statement)
        captured["params"] = params
        return _EmptyMappings()

    monkeypatch.setattr(db.session, "execute", fake_execute)

    PgVectorStore().query(10, 2, [0.1, -0.2, 0.3], top_k=3)

    sql = captured["sql"]
    params = captured["params"]
    assert "CAST(:query_embedding AS vector)" in sql
    assert "<=> CAST(:query_embedding AS vector)" in sql
    assert params["query_embedding"] == "[0.1,-0.2,0.3]"
    assert isinstance(params["query_embedding"], str)
    assert params["application_id"] == 10
    assert params["snapshot_version"] == 2
    assert params["top_k"] == 3
