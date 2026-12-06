"""Hybrid retrieval: keyword (BM25-style) + semantic (cosine) fused with reciprocal-rank fusion,
then rule-based reranking (exact article number, law-name match) and validity/version checks."""
import gzip
import math
import os
import pickle
import re
from collections import Counter

from legal_library.models import LegalDocument, Passage
from .embedding import cosine, get_embedder
from .topics import TOPICS
from .text import STOP, normalize, strip_al, terms

_SUFFIX = ("ات", "ون", "ين", "ان", "ها", "ه", "ا")


def stem(w):
    """Light Arabic stemmer for lexical matching only: verb prefixes (ي/ت), plural/feminine suffixes, 'ال'."""
    w = w[2:] if w.startswith("ال") and len(w) > 3 else w
    if len(w) > 4 and w[0] in "يت":
        w = w[1:]
    if len(w) > 4 and w[0] in "يت":
        w = w[1:]
    if len(w) > 5 and w.endswith(("ني", "نا")):
        w = w[:-2]
    for suf in _SUFFIX:
        if len(w) - len(suf) >= 3 and w.endswith(suf):
            w = w[:-len(suf)]
            break
    return w


_STOP_N = {normalize(w) for w in STOP} | {"ما", "هل", "كيف", "متي", "ماذا", "لماذا", "اين", "هو", "هي", "عن", "الي", "علي", "ذلك", "تلك", "التي", "الذي"}


def lterms(text):
    return [stem(t.replace("ء", "")) for t in terms(text) if t not in _STOP_N]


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


_IDX = {"sig": None}
_CACHE_NAME = ".rag_index.pkl.gz"


def _cache_path():
    from django.conf import settings
    import os
    return getattr(settings, "RAG_INDEX_CACHE", None) or os.path.join(str(settings.BASE_DIR), _CACHE_NAME)


def _build_index(sig=None, path=None):
    """Build the inverted index over passage text and persist it so a fresh worker loads instead of rebuilding."""
    inv, ln, art = {}, {}, {}
    for pid, norm, an in Passage.objects.order_by().values_list("id", "normalized", "article_number").iterator(chunk_size=2000):
        c = Counter(stem(w) for w in re.findall(r"\w+", norm or ""))
        ln[pid] = sum(c.values())
        for w, f in c.items():
            inv.setdefault(w, {})[pid] = f
        art[pid] = (normalize(an or "").split()[0:1] or [""])[0]
    if sig is None:
        sig = (Passage.objects.count(), Passage.objects.order_by("-id").values_list("id", flat=True).first())
    _IDX.update(sig=sig, inv=inv, ln=ln, art=art)
    if path is None:
        path = _cache_path()
    try:
        tmp = str(path) + ".tmp"
        with gzip.open(tmp, "wb", compresslevel=3) as f:
            pickle.dump({"sig": sig, "inv": inv, "ln": ln, "art": art}, f, protocol=4)
        os.replace(tmp, path)
    except Exception:
        pass
    return _IDX


def build_index_cache(force=True):
    """Rebuild the inverted index and write it to disk. Call this after ingesting documents."""
    if force:
        _IDX["sig"] = None
    return _build_index()


def _index():
    """In-process inverted index over passage text, loaded from disk when the library has not changed."""
    sig = (Passage.objects.count(), Passage.objects.order_by("-id").values_list("id", flat=True).first())
    if _IDX["sig"] == sig:
        return _IDX
    try:
        with gzip.open(_cache_path(), "rb") as f:
            blob = pickle.load(f)
        if blob.get("sig") == sig:
            _IDX.update(blob)
            return _IDX
    except Exception:
        pass
    return _build_index(sig)


def _shortlist(qs, query, limit=80):
    """Cheap first stage: BM25 top-N over an in-process inverted index plus exact article-number hits (no embeddings loaded)."""
    ix = _index()
    ids_all = set(qs.order_by().values_list("id", flat=True))
    if len(ids_all) <= limit:
        return list(ids_all)
    q_terms = set(lterms(query))
    art = detect_article(query)
    n = len(ids_all)
    avg = (sum(ix["ln"][i] for i in ids_all) / n) or 1
    sc = {}
    for w in q_terms:
        post = {pid: f for pid, f in ix["inv"].get(w, {}).items() if pid in ids_all}
        dfw = len(post)
        if not dfw:
            continue
        idf = math.log(1 + (n - dfw + 0.5) / (dfw + 0.5))
        for pid, tf in post.items():
            sc[pid] = sc.get(pid, 0.0) + idf * tf * 2.2 / (tf + 1.2 * (0.25 + 0.75 * ix["ln"][pid] / avg))
    ids = [i for i, _ in sorted(sc.items(), key=lambda x: -x[1])[:limit]]
    if art:
        ids += sorted(pid for pid in ids_all if ix["art"].get(pid) == art)[:30]
    return list(dict.fromkeys(ids))


GENERIC = {"قواعد", "عقوبه", "عقوبات", "حكم", "احكام", "شروط", "ماده", "مواد", "قانون", "مصر", "مصري", "المصري", "يجوز", "هل"}


def core_query(query):
    """Drop very common legal words (e.g. 'penalty', 'ruling') so the distinctive terms decide the match."""
    kept = [w for w in query.split() if normalize(w).replace("ال", "", 1) not in GENERIC and normalize(w) not in GENERIC]
    return " ".join(kept) if len(terms(" ".join(kept))) >= 1 else query


PENALTY_WORDS = ("عقوب", "يعاقب", "جزاء", "حكم")
AGGRAVATORS = ("سلاح", "اكراه", "ليلا", "كسر", "عصابه", "مسكون", "الطرق العامه", "عصي", "الات")
_ARTNUM = re.compile(r"^\d+$")
MIN_COVER = 0.6
MIN_SEM = 0.25


def _stem(t):
    return t[:max(3, len(t) - 2)]


CONCEPTS = {"ايجار": ["ايجار", "اجار", "مستاجر", "مؤجر", "موجر", "تاجير", "اجره المثل"]}


def topic_anchors(query):
    """Pointers (law fragment, article) from the curated topic index, strongest first."""
    qs_ = set(lterms(query))
    qn = normalize(query)

    def has(w):
        if isinstance(w, (list, tuple)):  # OR-group
            return any(has(x) for x in w)
        w = normalize(w)
        if w in CONCEPTS:
            return any(_has(normalize(x)) for x in CONCEPTS[w])
        return _has(w)

    def _has(w):
        return any(t == w or (len(w) >= 3 and t.startswith(w)) for t in qs_) or (len(w) >= 3 and w in qn)

    out = []
    for t in TOPICS:
        if all(has(w) for w in t.get("all", [])) and (not t.get("any") or any(has(w) for w in t["any"])) and not any(has(w) for w in t.get("none", [])):
            out += [(t["law"], a, i) for i, a in enumerate(t["arts"])]
    return out


def _unsupported(query, qs):
    """Query terms that appear nowhere in the library (foreign places, unrelated topics). Err toward refusing."""
    qt = [t.replace("ء", "") for t in dict.fromkeys(terms(query)) if len(t) > 2 and not t.isdigit() and t not in _STOP_N]
    if not qt:
        return True
    unknown = [t for t in qt if len(t) >= 3 and not qs.filter(normalized__contains=t[:max(3, len(t) - 1)]).exists()]
    return bool(unknown)


def _cover(query, text):
    qt = [t for t in dict.fromkeys(lterms(query)) if len(t) > 2 and not t.isdigit()]
    if not qt:
        return 0.0
    nt = normalize(text)
    return sum(1 for t in qt if t[:max(3, len(t) - 1)] in nt) / len(qt)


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
    anchors = topic_anchors(query) if art is None else []
    _qn = normalize(query)
    if art is None and not anchors and "سعر" in _qn and any(w in _qn for w in ("اليوم", "الان", "حاليا", "النهارده", "دلوقتي")):
        return []  # live market-data question, not a legal one
    if art is None and not anchors and any(x in _qn for x in ("جواز سفر", "جوازات السفر", "كره القدم")):
        return []  # administrative / non-legal topics not covered by the loaded laws
    if art is None and not anchors and _unsupported(query, qs):
        return []
    core = core_query(query) if art is None else query
    ids = _shortlist(qs, core)
    anchor_ids = {}
    for law, a, rank in anchors:
        for pid in qs.filter(document__title__contains=law, article_number=a).values_list("id", flat=True)[:1]:
            anchor_ids[pid] = rank
    ids = list(dict.fromkeys(list(ids) + list(anchor_ids)))
    cands = list(qs.filter(id__in=ids)) if ids else []
    if not cands:
        return []
    q_terms = [t for t in dict.fromkeys(lterms(core)) if len(t) > 1]
    n = len(cands)
    df = Counter()
    toks = {}
    for p in cands:
        t = lterms(p.text)
        toks[p.id] = t
        df.update(set(t))
    avg = sum(len(t) for t in toks.values()) / n or 1
    defn = bool(re.match(r"\s*(ما\s+(هو|هي|المقصود|معني)|تعريف|ماهو|ماهي)", normalize(query)))
    kw = {}
    for p in cands:
        tf = Counter(toks[p.id])
        s = 0.0
        for w in q_terms:
            if tf[w]:
                idf = math.log(1 + (n - df[w] + 0.5) / (df[w] + 0.5))
                s += idf * tf[w] * 2.2 / (tf[w] + 1.2 * (0.25 + 0.75 * len(toks[p.id]) / avg))
                if w in toks[p.id][:10]:  # the subject of an article is named in its first words
                    s += idf * 0.9
                if defn and toks[p.id][:1] == [w]:  # "what is X?" -> the article that starts with X
                    s += idf * 1.5
        if s:
            kw[p.id] = s
    qv = get_embedder().embed(core)
    sem = {p.id: cosine(qv, p.embedding) for p in cands}
    qn = normalize(query)
    top = max(kw.values()) if kw else 1.0
    penalty_q = any(w in qn for w in PENALTY_WORDS)
    scored = []
    for p in cands:
        is_art = bool(art) and normalize(p.article_number).split()[0:1] == [art]
        if p.id not in kw and not is_art and p.id not in anchor_ids:
            continue
        score = kw.get(p.id, 0.0) / top  # 0..1
        if p.id in anchor_ids:
            score += 4.0 - 0.8 * anchor_ids[p.id]
        score += 0.15 * sem[p.id]
        if penalty_q and not art:
            ptxt = normalize(p.text)
            has_pen = any(w in ptxt for w in ("يعاقب", "عقوبه", "الحبس", "السجن", "غرامه", "الاعدام"))
            score += 0.12 if has_pen else -0.25
            aggr = sum(1 for w in AGGRAVATORS if w in ptxt and w not in qn)
            score -= 0.07 * min(aggr, 3)
            if _ARTNUM.match(p.article_number or "") and p.document.doc_type != "constitution":
                pass
        if art and normalize(p.article_number).split()[0:1] == [art]:
            score += 1.0
        d = p.document
        key = " ".join(normalize(d.title.split("رقم")[0]).replace("المصري", "").replace("القانون", "قانون").split())
        if key and key in qn.replace("القانون", "قانون"):
            score += 0.3
        if d.doc_type == "constitution" and "دستور" in qn:
            score += 0.3
        status = d.repeal_status
        if status == "repealed":
            if not include_repealed:
                continue
            score *= 0.5
        elif status == "amended":
            score *= 0.97
        if not d.source_verified:
            score *= 0.97
        scored.append((score, p))
    if art:
        named = [x for x in scored if _law_named(x[1].document, qn)]
        pool = named or ([x for x in scored if True] if not any(_law_named(c.document, qn) for c in cands) else [])
        scored = [x for x in pool if normalize(x[1].article_number).split()[0:1] == [art]]
    else:
        rare = min(q_terms, key=lambda w: df.get(w, 0) or 10**9) if q_terms else None
        scored = [x for x in scored if x[1].id in anchor_ids or _cover(core, x[1].text) >= MIN_COVER and (sem[x[1].id] >= MIN_SEM or (_cover(core, x[1].text) >= 0.99 and sem[x[1].id] >= 0.1))]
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
