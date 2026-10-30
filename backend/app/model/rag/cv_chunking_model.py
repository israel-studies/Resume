"""
Splits Application CV snapshot text into overlapping chunks for retrieval.
"""


def chunk_cv_text(text, size=800, overlap=120):
    content = (text or "").strip()
    if not content:
        return []
    paragraphs = [part.strip() for part in content.split("\n") if part.strip()]
    joined = "\n\n".join(paragraphs) if paragraphs else content
    if len(joined) <= size:
        return [joined]
    chunks = []
    start = 0
    while start < len(joined):
        end = min(start + size, len(joined))
        chunks.append(joined[start:end])
        if end == len(joined):
            break
        start = max(0, end - overlap)
    return chunks
