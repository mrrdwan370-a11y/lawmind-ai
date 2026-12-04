import os

from django.http import FileResponse
from rest_framework.decorators import api_view, parser_classes
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.response import Response

from audit_logs.util import log
from case_management.models import Case
from rag_engine.retrieval import search
from subscriptions.models import check_and_record, get_plan
from .analyze import compare, extract_entities, missing_clauses
from .extract import UploadError, extract_text, flag_injection, validate_upload
from .models import UserDocument


def _d(d, full=False):
    o = {"id": d.id, "name": d.name, "ext": d.ext, "case": d.case_id, "status": d.status,
         "created_at": d.created_at, "suspicious_instructions": d.suspicious_instructions}
    if full:
        o.update(entities=d.entities, text=d.text[:20000])
    return o


def _own(request, pk):
    return UserDocument.objects.get(pk=pk, owner=request.user)


@api_view(["GET", "POST"])
@parser_classes([MultiPartParser, FormParser])
def documents(request):
    if request.method == "GET":
        qs = UserDocument.objects.filter(owner=request.user)
        if request.query_params.get("case"): qs = qs.filter(case_id=request.query_params["case"])
        return Response([_d(d) for d in qs[:200]])
    f = request.FILES.get("file")
    if not f: return Response({"detail": "file_required"}, status=400)
    case = None
    if request.data.get("case"):
        case = Case.objects.get(pk=request.data["case"], owner=request.user)
    try:
        ext = validate_upload(f)
    except UploadError as e:
        return Response({"detail": str(e)}, status=400)
    if not check_and_record(request.user, "upload"):
        return Response({"detail": "quota_exceeded"}, status=402)
    d = UserDocument.objects.create(owner=request.user, case=case, name=os.path.basename(f.name)[:240], ext=ext, file=f)
    try:
        text, _ = extract_text(d.file.open("rb"), ext)
    except Exception:
        text = ""
    d.text = text
    d.status = "ready" if text.strip() else "needs_ocr"
    d.suspicious_instructions = flag_injection(text)
    d.entities = extract_entities(text) if text else {}
    d.save()
    log(request, "document.upload", d.id)
    return Response(_d(d, True), status=201)


@api_view(["GET", "DELETE"])
def detail(request, pk):
    d = _own(request, pk)
    if request.method == "DELETE":
        d.file.delete(save=False); d.delete(); return Response(status=204)
    return Response(_d(d, True))


@api_view(["GET"])
def download(request, pk):
    d = _own(request, pk)
    return FileResponse(d.file.open("rb"), as_attachment=True, filename=d.name)


@api_view(["GET"])
def analyze_doc(request, pk):
    d = _own(request, pk)
    refs = []
    for ref in d.entities.get("legal_references", [])[:5]:
        refs += [{"reference": ref, "library_matches": [
            {"law": r["document_title"], "article": r["article_number"], "passage_id": r["passage_id"]}
            for r in search(ref, k=2)]}]
    return Response({"id": d.id, "entities": d.entities, "missing_clauses": missing_clauses(d.text),
                     "linked_references": refs, "suspicious_instructions": d.suspicious_instructions,
                     "summary_excerpt": d.text[:500]})


@api_view(["POST"])
def compare_docs(request):
    if not get_plan(request.user).document_comparison:
        return Response({"detail": "upgrade_required"}, status=402)
    a, b = _own(request, request.data["a"]), _own(request, request.data["b"])
    return Response(compare(a.text, b.text))


@api_view(["GET"])
def search_in_docs(request):
    q = (request.query_params.get("q") or "").strip().lower()
    out = []
    for d in UserDocument.objects.filter(owner=request.user, text__icontains=q)[:30] if q else []:
        i = d.text.lower().find(q)
        out.append({"id": d.id, "name": d.name, "snippet": d.text[max(0, i - 80): i + 160]})
    return Response(out)
