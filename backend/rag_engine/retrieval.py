"""Hybrid retrieval: keyword (BM25-style) + semantic (cosine) fused with reciprocal-rank fusion,
then rule-based reranking (exact article number, law-name match) and validity/version checks."""
import math
import re
from collections import Counter

from legal_library.models import LegalDocument, Passage
from .embedding import cosine, get_embedder
from .text import normalize, terms

ART_Q = re.compile(r"(?:مادة|المادة|ماده|article|art\.?)\s*[\(\[]?\s*([0-9٠-٩]+)", re.I)


def detect_article(query: str):
    m = ART_Q.search(query)
    return normalize(m.group(1)) if m else None


def _candidates(filters):
    qs = Passage.objects.select_related("document").filter(document__processing_status="ready")
    f = filters or {}
    if f.get("category"):
        qs = qs.filter(document__category__slug=f["category"])
    if f.get("jurisdiction"):
        qs = qs.filter(document__jurisdiction=f["jurisdiction"])
    if f.get("document_id"):
        qs = qs.filter(document_id=f["document_id"])
    if f.get("doc_type"):
        qs = qs.filter(document__doc_type=f["doc_type"])
    if f.get("year"):
        qs = qs.filter(document__publication_date__year=f["year"])
    if f.get("court"):
        qs = qs.filter(document__authority__icontains=f["court"])
    return list(qs)


def search(query: str, filters=None, k=8, include_repealed=False):
    cands = _candidates(filters)
    if not cands:
        return []
    q_terms = terms(query)
    n = len(cands)
    df = Counter()
    toks = {}
    for p in cands:
        t = terms(p.text)
        toks[p.id] = t
        df.update(set(t))
    avg = sum(len(t) for t in toks.values()) / n or 1
    kw = {}
    for p in cands:
        tf = Counter(toks[p.id])
        s = 0.0
        for w in q_terms:
            if tf[w]:
                idf = math.log(1 + (n - df[w] + 0.5) / (df[w] + 0.5))
                s += idf * tf[w] * 2.2 / (tf[w] + 1.2 * (0.25 + 0.75 * len(toks[p.id]) / avg))
        if s:
            kw[p.id] = s
    qv = get_embedder().embed(query)
    sem = {p.id: cosine(qv, p.embedding) for p in cands}
    kw_rank = {pid: r for r, (pid, _) in enumerate(sorted(kw.items(), key=lambda x: -x[1]))}
    sem_rank = {pid: r for r, (pid, s) in enumerate(sorted(sem.items(), key=lambda x: -x[1])) if s > 0.2}
    art = detect_article(query)
    qn = normalize(query)
    scored = []
    for p in cands:
        if p.id not in kw_rank and p.id not in sem_rank:
            continue
        score = 0.0
        if p.id in kw_rank:
            score += 1 / (60 + kw_rank[p.id])
        if p.id in sem_rank:
            score += 1 / (60 + sem_rank[p.id])
        # rerank signals
        if art and normalize(p.article_number).split()[0:1] == [art]:
            score += 0.03
        if normalize(p.document.title) in qn or any(w in normalize(p.document.title) for w in q_terms if len(w) > 3):
            score += 0.004
        d = p.document
        status = d.repeal_status
        if status == "repealed":
            if not include_repealed:
                continue
            score *= 0.5
        elif status == "amended":
            score *= 0.9
        if not d.source_verified:
            score *= 0.85
        scored.append((score, p))
    scored.sort(key=lambda x: -x[0])
    out = []
    for score, p in scored[:k]:
        d = p.document
        out.append({
            "passage_id": p.id, "document_id": d.id, "score": round(score, 5),
            "document_title": d.title, "category": d.category.name if d.category else "",
            "article_number": p.article_number, "page": p.page, "text": p.text,
            "jurisdiction": d.jurisdiction, "authority": d.authority,
            "publication_date": d.publication_date, "source": d.source_url or d.source_id,
            "repeal_status": d.repeal_status, "source_verified": d.source_verified,
            "keyword_score": round(kw.get(p.id, 0), 4), "semantic_score": round(sem[p.id], 4),
        })
    return out
