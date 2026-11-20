import hashlib
import io
from datetime import datetime, timezone
from pathlib import Path
from typing import List

import chromadb
from docx import Document
from google.genai import types
from pypdf import PdfReader

BASE_DIR = Path(__file__).resolve().parent
CHROMA_PATH = BASE_DIR / "chroma_db"
COLLECTION_NAME = "uploaded_documents"
EMBEDDING_MODEL = "gemini-embedding-001"
VISION_MODEL = "gemini-3.8-flash"

CHUNK_SIZE = 1000
CHUNK_OVERLAP = 150
EMBED_BATCH_SIZE = 100
TOP_K = 4

TEXT_EXTENSIONS = {".txt", ".md", ".csv", ".json", ".log"}
IMAGE_MIME_TYPES = {
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".webp": "image/webp",
    ".gif": "image/gif",
}
SUPPORTED_EXTENSIONS = {".pdf", ".docx"} | TEXT_EXTENSIONS | set(IMAGE_MIME_TYPES)

_chroma_client = chromadb.PersistentClient(path=str(CHROMA_PATH))
_collection = _chroma_client.get_or_create_collection(
    name=COLLECTION_NAME,
    metadata={"hnsw:space": "cosine"},
)


def file_extension(filename: str) -> str:
    return Path(filename or "").suffix.lower()


def extract_text(client, filename: str, data: bytes) -> str:
    """Returns plain text from a supported file. Images are described by Gemini vision."""
    ext = file_extension(filename)
    if ext == ".pdf":
        reader = PdfReader(io.BytesIO(data))
        return "\n".join(page.extract_text() or "" for page in reader.pages)
    if ext == ".docx":
        document = Document(io.BytesIO(data))
        parts = [p.text for p in document.paragraphs]
        for table in document.tables:
            for row in table.rows:
                parts.append(" | ".join(cell.text for cell in row.cells))
        return "\n".join(parts)
    if ext in TEXT_EXTENSIONS:
        return data.decode("utf-8", errors="replace")
    if ext in IMAGE_MIME_TYPES:
        response = client.models.generate_content(
            model=VISION_MODEL,
            contents=[
                types.Part.from_bytes(data=data, mime_type=IMAGE_MIME_TYPES[ext]),
                "Extract all visible text from this image exactly as written. Then describe the "
                "image's content in a few sentences. Return plain text only.",
            ],
        )
        return response.text or ""
    raise ValueError(f"Unsupported file type '{ext or filename}'.")


def chunk_text(text: str) -> List[str]:
    text = " ".join(text.split())
    chunks = []
    start = 0
    while start < len(text):
        chunks.append(text[start:start + CHUNK_SIZE])
        if start + CHUNK_SIZE >= len(text):
            break
        start += CHUNK_SIZE - CHUNK_OVERLAP
    return chunks


def embed_texts(client, texts: List[str], task_type: str) -> List[List[float]]:
    vectors: List[List[float]] = []
    for i in range(0, len(texts), EMBED_BATCH_SIZE):
        response = client.models.embed_content(
            model=EMBEDDING_MODEL,
            contents=texts[i:i + EMBED_BATCH_SIZE],
            config=types.EmbedContentConfig(task_type=task_type),
        )
        vectors.extend(embedding.values for embedding in response.embeddings)
    return vectors


def ingest_document(client, filename: str, data: bytes) -> dict:
    """Extracts, chunks, embeds and stores a file in ChromaDB. Re-uploading the same bytes overwrites its chunks."""
    text = extract_text(client, filename, data).strip()
    chunks = chunk_text(text)
    if not chunks:
        raise ValueError("No readable text could be found in this file.")

    document_id = hashlib.sha256(data).hexdigest()[:32]
    uploaded_at = datetime.now(timezone.utc).isoformat()
    embeddings = embed_texts(client, chunks, task_type="RETRIEVAL_DOCUMENT")

    _collection.upsert(
        ids=[f"{document_id}-{i}" for i in range(len(chunks))],
        embeddings=embeddings,
        documents=chunks,
        metadatas=[
            {
                "document_id": document_id,
                "filename": filename,
                "chunk_index": i,
                "uploaded_at": uploaded_at,
            }
            for i in range(len(chunks))
        ],
    )
    return {
        "document_id": document_id,
        "filename": filename,
        "chunks": len(chunks),
        "characters": len(text),
    }


def retrieve(client, query: str, top_k: int = TOP_K) -> List[dict]:
    """Returns the chunks most similar to the query, best match first."""
    if _collection.count() == 0:
        return []
    query_vector = embed_texts(client, [query], task_type="RETRIEVAL_QUERY")[0]
    result = _collection.query(query_embeddings=[query_vector], n_results=top_k)
    return [
        {"text": doc, "filename": meta["filename"], "distance": dist}
        for doc, meta, dist in zip(
            result["documents"][0], result["metadatas"][0], result["distances"][0]
        )
    ]
