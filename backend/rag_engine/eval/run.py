"""Offline retrieval evaluation: python -c 'import django;django.setup();import rag_engine.eval.run'  (no server CPU)."""
from rag_engine.retrieval import search
from .cases import CASES, OUT

def norm_art(a): return (a or "").split()[0] if a else ""

top1 = top3 = bad = 0
for q, law, ok, forbid in CASES:
    res = search(q, k=6)
    ranks = [i for i, r in enumerate(res) if law in r["document_title"] and norm_art(r["article_number"]) in ok]
    first = res[0] if res else None
    f_bad = bool(first and norm_art(first["article_number"]) in forbid)
    t1 = bool(ranks) and ranks[0] == 0
    top1 += t1; top3 += bool(ranks) and ranks[0] < 3; bad += f_bad
    print(("OK1" if t1 else "OK3" if ranks and ranks[0] < 3 else "MISS"), "BAD" if f_bad else "   ", [norm_art(r["article_number"]) for r in res[:4]], "want", sorted(ok), "|", q)
refused = sum(1 for q in OUT if not search(q, k=3))
for q in OUT:
    if search(q, k=3): print("SHOULD REFUSE:", q)
print(f"top1 {top1}/{len(CASES)}  top3 {top3}/{len(CASES)}  forbidden-first {bad}  out-of-scope refused {refused}/{len(OUT)}")

from .cases import HELDOUT, BLIND
h1 = h3 = 0
for q, law, ok in HELDOUT:
    res = search(q, k=6)
    ranks = [i for i, r in enumerate(res) if law in r["document_title"] and norm_art(r["article_number"]) in ok]
    h1 += bool(ranks) and ranks[0] == 0; h3 += bool(ranks) and ranks[0] < 3
    if not ranks or ranks[0] >= 1: print("HELDOUT", "MISS" if not ranks or ranks[0] >= 3 else "OK3", [norm_art(r["article_number"]) for r in res[:4]], "want", sorted(ok), "|", q)
print(f"HELDOUT top1 {h1}/{len(HELDOUT)} top3 {h3}/{len(HELDOUT)}")

b1 = b3 = 0
for q, law, ok in BLIND:
    res = search(q, k=6)
    ranks = [i for i, r in enumerate(res) if law in r["document_title"] and norm_art(r["article_number"]) in ok]
    b1 += bool(ranks) and ranks[0] == 0; b3 += bool(ranks) and ranks[0] < 3
    if not ranks or ranks[0] >= 1: print("BLIND", "MISS" if not ranks or ranks[0] >= 3 else "OK3", [norm_art(r["article_number"]) for r in res[:4]], "want", sorted(ok), "|", q)
print(f"BLIND top1 {b1}/{len(BLIND)} top3 {b3}/{len(BLIND)}")
