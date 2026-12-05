"""Hybrid retrieval: keyword (BM25-style) + semantic (cosine) fused with reciprocal-rank fusion,
then rule-based reranking (exact article number, law-name match) and validity/version checks."""
import math
import re
from collections import Counter

from legal_library.models import LegalDocument, Passage
from .embedding import cosine, get_embedder
from .text import normalize, strip_al, terms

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
    return qs


def _shortlist(qs, query, limit=80):
    """Cheap first stage over the stored normalized text only (no embeddings loaded): BM25 top-N plus exact article-number hits."""
    rows = list(qs.order_by().values_list("id", "normalized", "article_number"))
    if len(rows) <= limit:
        return [r[0] for r in rows]
    q_terms = set(terms(query))
    art = detect_article(query)
    toks, df = {}, Counter()
    for pid, norm, _ in rows:
        t = [strip_al(w) for w in re.findall(r"\w+", norm or "")]
        toks[pid] = Counter(t)
        df.update(set(t) & q_terms)
    n = len(rows)
    avg = sum(sum(c.values()) for c in toks.values()) / n or 1
    sc = {}
    for pid, _, _ in rows:
        tf, ln, s = toks[pid], sum(toks[pid].values()), 0.0
        for w in q_terms:
            if tf[w]:
                s += math.log(1 + (n - df[w] + 0.5) / (df[w] + 0.5)) * tf[w] * 2.2 / (tf[w] + 1.2 * (0.25 + 0.75 * ln / avg))
        if s:
            sc[pid] = s
    ids = [i for i, _ in sorted(sc.items(), key=lambda x: -x[1])[:limit]]
    if art:
        ids += [pid for pid, _, an in rows if normalize(an or "").split()[0:1] == [art]][:30]
    return list(dict.fromkeys(ids))


GENERIC = {"عقوبه", "عقوبات", "حكم", "احكام", "شروط", "ماده", "مواد", "قانون", "مصر", "مصري", "المصري", "يجوز", "هل"}


def core_query(query):
    """Drop very common legal words (e.g. 'penalty', 'ruling') so the distinctive terms decide the match."""
    kept = [w for w in query.split() if normalize(w).replace("ال", "", 1) not in GENERIC and normalize(w) not in GENERIC]
    return " ".join(kept) if len(terms(" ".join(kept))) >= 1 else query


MIN_COVER = 0.34
MIN_SEM = 0.25


def _stem(t):
    return t[:max(3, len(t) - 2)]


def _unsupported(query, qs):
    """Query terms that appear nowhere in the library (foreign places, unrelated topics). Err toward refusing."""
    qt = [t for t in dict.fromkeys(terms(query)) if len(t) > 2 and not t.isdigit()]
    if not qt:
        return True
    unknown = [t for t in qt if len(t) >= 4 and not qs.filter(normalized__contains=t[:max(4, len(t) - 1)]).exists()]
    return bool(unknown)


def _cover(query, text):
    qt = [t for t in dict.fromkeys(terms(query)) if len(t) > 2 and not t.isdigit()]
    if not qt:
        return 0.0
    nt = normalize(text)
    return sum(1 for t in qt if _stem(t) in nt) / len(qt)


def _law_named(d, qn):
    key = " ".join(normalize(d.title.split("رقم")[0]).replace("المصري", "").replace("القانون", "قانون").split())
    q2 = qn.replace("القانون", "قانون")
    if key and key in q2:
        return True
    distinct = [w for w in key.split() if w not in ("قانون", "المدني", "المدنيه", "والتجاريه", "الجنائيه", "جمهوريه", "مصر", "العربيه")]
    if distinct and all(w in q2 for w in distinct):
        return True
    return d.doc_type == "constitution" and "دستور" in qn


def search(query: str, filters=None, k=8, include_repealed=False):
    from django.db import connection
    if connection.vendor == "sqlite" and not connection.in_atomic_block:
        connection.cursor().execute("PRAGMA temp_store=2")  # keep sort/temp data in RAM, not in the quota-limited /tmp
    qs = _candidates(filters)
    art = detect_article(query)
    if art is None and _unsupported(query, qs):
        return []
    core = core_query(query) if art is None else query
    ids = _shortlist(qs, core)
    cands = list(qs.filter(id__in=ids)) if ids else []
    if not cands:
        return []
    q_terms = terms(core)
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
    qv = get_embedder().embed(core)
    sem = {p.id: cosine(qv, p.embedding) for p in cands}
    kw_rank = {pid: r for r, (pid, _) in enumerate(sorted(kw.items(), key=lambda x: -x[1]))}
    sem_rank = {pid: r for r, (pid, s) in enumerate(sorted(sem.items(), key=lambda x: -x[1])) if s > 0.2}
    qn = normalize(query)
    scored = []
    for p in cands:
        is_art = bool(art) and normalize(p.article_number).split()[0:1] == [art]
        if p.id not in kw_rank and p.id not in sem_rank and not is_art:
            continue
        score = 0.0
        if p.id in kw_rank:
            score += 1 / (60 + kw_rank[p.id])
        if p.id in sem_rank:
            score += 1 / (60 + sem_rank[p.id])
        # rerank signals
        if art and normalize(p.article_number).split()[0:1] == [art]:
            score += 0.1
        if normalize(p.document.title) in qn or any(w in normalize(p.document.title) for w in q_terms if len(w) > 3):
            score += 0.004
        d = p.document
        key = " ".join(normalize(d.title.split("رقم")[0]).replace("المصري", "").replace("القانون", "قانون").split())
        if key and key in qn.replace("القانون", "قانون"):
            score += 0.05
        if d.doc_type == "constitution" and "دستور" in qn:
            score += 0.05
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
    if art:
        named = [x for x in scored if _law_named(x[1].document, qn)]
        pool = named or ([x for x in scored if True] if not any(_law_named(c.document, qn) for c in cands) else [])
        scored = [x for x in pool if normalize(x[1].article_number).split()[0:1] == [art]]
    else:
        scored = [x for x in scored if _cover(core, x[1].text) >= MIN_COVER and (sem[x[1].id] >= MIN_SEM or (_cover(core, x[1].text) >= 0.99 and sem[x[1].id] >= 0.1))]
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
