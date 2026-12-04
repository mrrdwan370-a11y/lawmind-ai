import difflib
import re

from rag_engine.text import normalize

AR_DIG = str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789")
DATE_RE = re.compile(r"\b(\d{4}[-/]\d{1,2}[-/]\d{1,2}|\d{1,2}[-/]\d{1,2}[-/]\d{4})\b")
AMOUNT_RE = re.compile(r"(\d[\d,\.]*)\s*(جنيه|جنية|دولار|يورو|EGP|USD|EUR|LE|\$|€)", re.I)
REF_RE = re.compile(r"(?:قانون\s*رقم\s*\d+\s*لسنة\s*\d{4}|(?:المادة|مادة)\s*\(?\d+\)?|Law\s+No\.?\s*\d+\s+of\s+\d{4}|Article\s+\d+)", re.I)
NAME_RE = re.compile(r"(?:السيد|السيدة|الأستاذ|المدعي|المدعى عليه|الطرف الأول|الطرف الثاني)[/:\s]+([^\n،,.;]{3,40})")

CLAUSES = {  # a generic contract checklist; presence by keyword only, not a legal opinion
    "termination": ["انهاء", "فسخ", "terminat"], "governing_law": ["القانون الواجب", "القانون المصري", "governing law"],
    "dispute_resolution": ["تحكيم", "اختصاص", "القضاء", "arbitrat", "jurisdiction"],
    "payment_terms": ["الثمن", "الاجره", "المقابل", "سداد", "payment"], "duration": ["مده العقد", "مدة العقد", "term of", "duration"],
    "confidentiality": ["السريه", "سريه", "confidential"], "liability": ["المسووليه", "التعويض", "liabilit", "indemn"],
    "force_majeure": ["القوه القاهره", "force majeure"],
}


def extract_entities(text: str):
    t = text.translate(AR_DIG)
    return {
        "dates": sorted(set(DATE_RE.findall(t)))[:50],
        "amounts": sorted({" ".join(m) for m in AMOUNT_RE.findall(t)})[:50],
        "legal_references": sorted({m.strip() for m in REF_RE.findall(t)})[:50],
        "names": sorted({m.strip() for m in NAME_RE.findall(t)})[:30],
        "signature_indicators": [m.group(0) for m in re.finditer(r"(التوقيع|توقيع|Signature|Signed)[^\n]{0,30}", t)][:10],
        "signature_note": "Text markers only; this is not proof of authenticity.",
    }


def missing_clauses(text: str):
    n = normalize(text)
    return [c for c, kws in CLAUSES.items() if not any(normalize(k) in n for k in kws)]


def compare(a: str, b: str):
    la = [x.strip() for x in a.splitlines() if x.strip()]
    lb = [x.strip() for x in b.splitlines() if x.strip()]
    diff = []
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, la, lb, autojunk=False).get_opcodes():
        if tag != "equal":
            diff.append({"change": tag, "a": la[i1:i2], "b": lb[j1:j2]})
    ratio = difflib.SequenceMatcher(None, a, b, autojunk=False).quick_ratio() if len(a) + len(b) < 200000 else None
    return {"differences": diff[:200], "similarity": round(ratio, 3) if ratio else None,
            "clauses_missing_in_a": missing_clauses(a), "clauses_missing_in_b": missing_clauses(b)}
