"""Local document ingestion and hybrid keyword/optional Ollama embedding retrieval."""

from __future__ import annotations

import io
import json
import math
import re
from pathlib import Path

from . import config, storage
from .capabilities.formats import FORMATS, extract
from .inference import embed
from .inference_types import Cancellation, Cancelled, InferenceError

WORD_RE = re.compile(r"[^\W_]{2,}", re.UNICODE)


def sensitive_content(text: str, terms: list[str] | None = None) -> bool:
    from .tools import SECRET_RE

    markers = re.search(
        r"-----BEGIN [A-Z ]*PRIVATE KEY-----|\b(?:ghp_|github_pat_|sk-)[A-Za-z0-9_-]{16,}|\b(?:AWS_SECRET_ACCESS_KEY|API_KEY|ACCESS_TOKEN|REFRESH_TOKEN|CLIENT_SECRET|PASSWORD)\b[\"']?\s*[:=]"
        r"|\bAuthorization[\"']?\s*[:=]\s*[\"']?(?:Bearer|Basic)\s+\S+",
        text,
        re.IGNORECASE,
    )
    folded = text.casefold()
    if terms is None:
        terms = config.load_settings().sensitive_content_terms
    return bool(
        SECRET_RE.search(text) or markers or any(term.strip().casefold() in folded for term in terms if term.strip())
    )


def chunk_text(text: str, size: int = 900, overlap: int = 130) -> list[str]:
    text = re.sub(r"\s+", " ", text).strip()
    if not text:
        return []
    out = []
    start = 0
    while start < len(text):
        end = min(start + size, len(text))
        if end < len(text):
            split = text.rfind(" ", start + size // 2, end)
            if split > start:
                end = split
        out.append(text[start:end].strip())
        if end == len(text):
            break
        start = max(start + 1, end - overlap)
    return out


def extract_chunks(
    filename: str, data: bytes, cancel: Cancellation | None = None
) -> list[tuple[int | None, int, str, list | None]]:
    cancel = cancel or Cancellation()
    name = Path(filename).name
    from .capabilities.scopedfs import sensitive

    if sensitive(Path(filename)):
        raise ValueError("Sensitive document name excluded from indexing")
    suffix = Path(name).suffix.lower()
    if suffix not in FORMATS:
        raise ValueError("Only supported local document and source file formats are accepted")
    if not data or len(data) > config.MAX_FILE_BYTES:
        raise ValueError("File must contain data and be 5 MB or smaller")
    pages: list[tuple[int | None, str]] = []
    if suffix == ".pdf":
        try:
            from pypdf import PdfReader
        except ImportError as exc:
            raise ValueError("Install pypdf to upload PDFs: pip install pypdf") from exc
        try:
            reader = PdfReader(io.BytesIO(data))
            if reader.is_encrypted:
                raise ValueError("Encrypted PDFs are not supported")
            if len(reader.pages) > 100:
                raise ValueError("PDFs cannot exceed 100 pages")
            for number, pdf_page in enumerate(reader.pages, 1):
                pages.append((number, pdf_page.extract_text() or ""))
        except ValueError:
            raise
        except Exception as exc:
            raise ValueError("Could not parse PDF") from exc
    else:
        try:
            pages = extract(name, data)
        except UnicodeDecodeError as exc:
            raise ValueError("Text files must be UTF-8") from exc

    terms = config.load_settings().sensitive_content_terms
    if any(sensitive_content(content, terms) for _, content in pages):
        raise ValueError("Sensitive document content excluded from indexing")

    chunks: list[tuple[int | None, int, str, list | None]] = []
    for page, content in pages:
        for item in chunk_text(content):
            cancel.check()
            if len(chunks) >= 1500:
                raise ValueError("Document exceeds the bounded chunk count")
            vector = None
            if config.EMBED_MODEL:
                try:
                    vector = embed(item, cancel)
                except Cancelled:
                    raise
                except InferenceError:
                    vector = None
            chunks.append((page, len(chunks) + 1, item, vector))
    if not chunks:
        raise ValueError("No extractable text was found in the document (scanned PDFs need OCR)")
    return chunks


def ingest_bytes(filename: str, data: bytes, cancel: Cancellation | None = None) -> dict:
    name = Path(filename).name
    chunks = extract_chunks(filename, data, cancel)
    if cancel:
        cancel.check()
    doc_id = storage.add_document(name, chunks)
    return {"id": doc_id, "name": name, "chunks": len(chunks)}


def cosine(a: list[float], b: list[float]) -> float:
    if len(a) != len(b) or not a:
        return 0.0
    norm = math.sqrt(sum(x * x for x in a) * sum(x * x for x in b))
    return sum(x * y for x, y in zip(a, b)) / norm if norm else 0.0


def retrieve(
    query: str,
    top_k: int = 4,
    *,
    semantic: bool = True,
    cancel: Cancellation | None = None,
    query_vector: list[float] | None = None,
) -> list[dict]:
    cancel = cancel or Cancellation()
    cancel.check()
    if not storage.has_documents():
        return []
    terms = set(WORD_RE.findall(query.lower()))
    q_vec = query_vector or []
    if query_vector is None and semantic and config.EMBED_MODEL and storage.has_embeddings():
        try:
            q_vec = embed(query, cancel)
        except Cancelled:
            raise
        except InferenceError:
            pass  # Continue with keyword retrieval while Ollama embed model is down.
    scored = []
    screening_terms = config.load_settings().sensitive_content_terms
    for row in storage.iter_chunks():
        cancel.check()
        if sensitive_content(row["content"], screening_terms):
            continue
        words = set(WORD_RE.findall(row["content"].lower()))
        lexical = len(terms & words) / max(1, len(terms))
        vector = json.loads(row["embedding"]) if row["embedding"] and q_vec else []
        similarity = max(0, cosine(q_vec, vector)) if vector else 0.0
        score = (0.35 * lexical + 0.65 * similarity) if q_vec and vector else lexical
        if score <= 0:
            continue
        citation = str(row.get("path") or row["name"])
        if row["page"]:
            citation += f" p.{row['page']}"
        citation += f" chunk {row['chunk_no']}"
        scored.append({"citation": citation, "content": row["content"][:1100], "score": round(score, 3)})
        if len(scored) > 16:
            scored.sort(key=lambda item: item["score"], reverse=True)
            del scored[8:]
    return sorted(scored, key=lambda x: x["score"], reverse=True)[: max(1, min(top_k, 8))]
