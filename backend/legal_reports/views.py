from django.http import HttpResponse
from rest_framework.decorators import api_view
from rest_framework.response import Response

from audit_logs.util import log
from case_management.analysis import analyze
from case_management.models import Case
from document_processing.analyze import extract_entities, missing_clauses
from document_processing.models import UserDocument
from rag_engine.retrieval import search
from subscriptions.models import get_plan
from .builders import TYPES, _fmt, assemble, render_docx, render_pdf


def _refs(results):
    return [f"{r['document_title']}" + (f"، مادة {r['article_number']}" if r["article_number"] else "")
            + (f" ({r['source']})" if r["source"] else "") + f" [{r['repeal_status']}, "
            + ("verified" if r["source_verified"] else "unverified") + "]" for r in results]


@api_view(["GET"])
def types(request):
    return Response([{"kind": k, "name_en": v[0], "name_ar": v[1]} for k, v in TYPES.items()])


@api_view(["POST"])
def generate(request):
    """body: kind, lang, fmt (docx|pdf), title?, and one of case_id | document_id(s) | query."""
    if not get_plan(request.user).reports:
        return Response({"detail": "upgrade_required"}, status=402)
    d = request.data
    kind, lang, fmt = d.get("kind", "research"), d.get("lang", "ar"), d.get("fmt", "docx")
    if kind not in TYPES or fmt not in ("docx", "pdf"):
        return Response({"detail": "invalid_kind_or_format"}, status=400)
    sections, refs, title = [], [], d.get("title", "")
    if d.get("case_id"):
        c = Case.objects.get(pk=d["case_id"], owner=request.user)
        res, _ = analyze(c, request.user)
        title = title or c.title
        for key, val in res.items():
            if key == "relevant_legal_articles":
                refs = [f"{x['law']} art. {x['article']} ({x['source']})" for x in val]
                continue
            if val not in (None, [], {}, ""):
                sections.append((key.replace("_", " ").title(), _fmt(val)))
    elif d.get("document_id") or d.get("document_ids"):
        ids = d.get("document_ids") or [d["document_id"]]
        for doc in UserDocument.objects.filter(pk__in=ids, owner=request.user):
            ent = doc.entities or extract_entities(doc.text)
            sections.append((doc.name, _fmt(ent) + ["", "Missing clauses (keyword check): " + ", ".join(missing_clauses(doc.text) or ["none"])]
                             + ["", doc.text[:1500]]))
            title = title or doc.name
    else:
        q = d.get("query", "")
        if not q:
            return Response({"detail": "source_required"}, status=400)
        results = search(q, k=10)
        title = title or q
        if not results:
            sections.append(("Result", ["No stored sources match this query."]))
        for i, r in enumerate(results, 1):
            sections.append((f"[{i}] {r['document_title']} {r['article_number']}", [r["text"][:1200]]))
        refs = _refs(results)
    rep = assemble(kind, title, sections, refs, lang)
    data = render_pdf(rep) if fmt == "pdf" else render_docx(rep)
    log(request, "report.generate", kind, fmt=fmt)
    ct = "application/pdf" if fmt == "pdf" else "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    resp = HttpResponse(data, content_type=ct)
    resp["Content-Disposition"] = f'attachment; filename="lawmind-{kind}.{fmt}"'
    return resp
