import re

from legal_library.models import LegalDocument, Passage
from .embedding import get_embedder
from .text import normalize

ARTICLE_RE = re.compile(
    r"(?m)^\s*(?:مادة|المادة|ماده)\s*[\(\[]?\s*([0-9٠-٩]+(?:\s*مكرر[اة]?(?:\s*\(?[أ-ي]\)?)?)?)\s*[\)\]]?\s*[:\-–]?\s*"
    r"|^\s*Article\s+([0-9]+(?:\s*bis)?)\s*[:\-–.]?\s*", re.I)


def split_articles(text: str):
    """Split a law text into (article_number, body) chunks. Falls back to paragraph chunks."""
    matches = list(ARTICLE_RE.finditer(text))
    out = []
    if matches:
        for i, m in enumerate(matches):
            end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
            num = (m.group(1) or m.group(2) or "").strip()
            body = text[m.end():end].strip()
            if body:
                out.append((num, body))
        return out
    chunk, size = [], 0
    for para in re.split(r"\n\s*\n", text):
        para = para.strip()
        if not para:
            continue
        chunk.append(para)
        size += len(para)
        if size > 900:
            out.append(("", "\n\n".join(chunk)))
            chunk, size = [], 0
    if chunk:
        out.append(("", "\n\n".join(chunk)))
    return out


def index_document(doc: LegalDocument, pages=None):
    """(Re)build passages for a document from `doc.full_text`. `pages` maps char offsets optionally."""
    doc.passages.all().delete()
    emb = get_embedder()
    objs = []
    for pos, (num, body) in enumerate(split_articles(doc.full_text)):
        objs.append(Passage(document=doc, position=pos, article_number=num, text=body,
                            normalized=normalize(body), embedding=emb.embed(body),
                            embedding_model=emb.name))
    Passage.objects.bulk_create(objs)
    return len(objs)


def reindex_all():
    emb = get_embedder()
    n = 0
    for p in Passage.objects.all().iterator():
        p.normalized = normalize(p.text)
        p.embedding = emb.embed(p.text)
        p.embedding_model = emb.name
        p.save(update_fields=["normalized", "embedding", "embedding_model"])
        n += 1
    return n
