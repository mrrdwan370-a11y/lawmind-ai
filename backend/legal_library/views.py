from django.db.models import Q
from rest_framework import serializers, status
from rest_framework.decorators import api_view, parser_classes, permission_classes
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.response import Response

from audit_logs.permissions import IsAdminRole
from audit_logs.util import log
from document_processing.extract import UploadError, extract_text, validate_upload
from rag_engine.indexing import index_document
from rag_engine.retrieval import search as hybrid_search
from .models import Bookmark, Category, LegalDocument, Passage, RecentlyOpened, SearchLog


class DocSer(serializers.ModelSerializer):
    category_name = serializers.CharField(source="category.name_en", read_only=True, default="")
    category_name_ar = serializers.CharField(source="category.name_ar", read_only=True, default="")
    passage_count = serializers.SerializerMethodField()

    class Meta:
        model = LegalDocument
        exclude = ("full_text", "file", "uploaded_by", "verified_by")

    def get_passage_count(self, o):
        return o.passages.count()


@api_view(["GET"])
def categories(request):
    return Response([{"slug": c.slug, "name_ar": c.name_ar, "name_en": c.name_en,
                      "documents": c.documents.filter(processing_status="ready").count()} for c in Category.objects.all()])


@api_view(["GET"])
def documents(request):
    qs = LegalDocument.objects.filter(processing_status="ready").select_related("category")
    p = request.query_params
    if p.get("category"): qs = qs.filter(category__slug=p["category"])
    if p.get("type"): qs = qs.filter(doc_type=p["type"])
    if p.get("q"): qs = qs.filter(Q(title__icontains=p["q"]) | Q(authority__icontains=p["q"]))
    if p.get("year"): qs = qs.filter(publication_date__year=p["year"])
    qs = qs.order_by({"title": "title", "date": "-publication_date"}.get(p.get("sort"), "-created_at"))
    return Response(DocSer(qs[:100], many=True).data)


@api_view(["GET"])
def document_detail(request, pk):
    d = LegalDocument.objects.get(pk=pk, processing_status="ready")
    RecentlyOpened.objects.update_or_create(user=request.user, document=d)
    data = DocSer(d).data
    data["passages"] = [{"id": p.id, "article_number": p.article_number, "page": p.page, "text": p.text}
                        for p in d.passages.all()[:500]]
    return Response(data)


@api_view(["GET"])
def search(request):
    q = (request.query_params.get("q") or "").strip()
    if not q:
        return Response({"results": []})
    filters = {k: request.query_params[k] for k in ("category", "jurisdiction", "document_id", "doc_type", "year", "court")
               if request.query_params.get(k)}
    res = hybrid_search(q, filters, k=int(request.query_params.get("k", 10)),
                        include_repealed=request.query_params.get("include_repealed") == "1")
    SearchLog.objects.create(user=request.user, query=q[:300], results=len(res))
    return Response({"query": q, "count": len(res), "results": res})


@api_view(["GET"])
def recent_searches(request):
    seen, out = set(), []
    for s in SearchLog.objects.filter(user=request.user)[:50]:
        if s.query not in seen:
            seen.add(s.query); out.append(s.query)
    return Response(out[:10])


@api_view(["GET"])
def recent_documents(request):
    ds = [r.document for r in RecentlyOpened.objects.filter(user=request.user).select_related("document")[:10]]
    return Response(DocSer(ds, many=True).data)


@api_view(["GET", "POST"])
def bookmarks(request):
    if request.method == "POST":
        p = Passage.objects.get(pk=request.data["passage_id"])
        b, _ = Bookmark.objects.update_or_create(user=request.user, passage=p, defaults={
            "note": request.data.get("note", ""), "highlight": request.data.get("highlight", "")})
        return Response({"id": b.id}, status=201)
    return Response([{"id": b.id, "passage_id": b.passage_id, "document_title": b.passage.document.title,
                      "article_number": b.passage.article_number, "text": b.passage.text, "note": b.note,
                      "highlight": b.highlight} for b in Bookmark.objects.filter(user=request.user).select_related("passage__document")])


@api_view(["DELETE"])
def bookmark_delete(request, pk):
    Bookmark.objects.filter(pk=pk, user=request.user).delete()
    return Response(status=204)


@api_view(["POST"])
@permission_classes([IsAdminRole])
@parser_classes([MultiPartParser, FormParser])
def upload(request):
    """Admin ingestion: upload a PDF/DOCX/TXT with full citation metadata, extract, split, index."""
    f = request.FILES.get("file")
    if not f:
        return Response({"detail": "file_required"}, status=400)
    try:
        ext = validate_upload(f)
        if ext in ("jpg", "jpeg", "png"):
            raise UploadError("use_ocr_review_flow_for_images")
    except UploadError as e:
        return Response({"detail": str(e)}, status=400)
    d = request.data
    cat = Category.objects.filter(slug=d.get("category")).first()
    doc = LegalDocument.objects.create(
        title=d.get("title") or f.name, category=cat, jurisdiction=d.get("jurisdiction", "EG"),
        doc_type=d.get("doc_type", "law"), authority=d.get("authority", ""),
        publication_date=d.get("publication_date") or None, effective_date=d.get("effective_date") or None,
        amendment_history=d.get("amendment_history", ""), repeal_status=d.get("repeal_status", "unknown"),
        source_url=d.get("source_url", ""), source_id=d.get("source_id", ""),
        source_level=d.get("source_level", "unknown"), copyright_notice=d.get("copyright_notice", ""),
        downloadable=d.get("downloadable") in ("1", "true", "True", True),
        file=f, uploaded_by=request.user, processing_status="processing")
    try:
        text, pages = extract_text(doc.file.open("rb"), ext)
        if not text.strip():
            raise UploadError("no_text_extracted_scanned_file_needs_ocr")
        doc.full_text, doc.page_count = text, len(pages)
        doc.save()
        n = index_document(doc)
        doc.processing_status = "ready"
    except Exception as e:  # noqa
        doc.processing_status, doc.processing_error = "failed", str(e)[:500]
    doc.save()
    log(request, "library.upload", doc.id, status=doc.processing_status)
    return Response({"id": doc.id, "status": doc.processing_status, "error": doc.processing_error},
                    status=201 if doc.processing_status == "ready" else 422)


@api_view(["POST"])
@permission_classes([IsAdminRole])
def verify(request, pk):
    d = LegalDocument.objects.get(pk=pk)
    d.source_verified = bool(request.data.get("verified", True))
    d.verified_by = request.user if d.source_verified else None
    for k in ("repeal_status", "amendment_history", "source_level"):
        if k in request.data:
            setattr(d, k, request.data[k])
    d.save()
    log(request, "library.verify", d.id, verified=d.source_verified, repeal=d.repeal_status)
    return Response({"id": d.id, "source_verified": d.source_verified, "repeal_status": d.repeal_status})


@api_view(["GET"])
@permission_classes([IsAdminRole])
def pipeline(request):
    """Ingestion pipeline status for the admin dashboard."""
    rows = LegalDocument.objects.all()[:200]
    return Response([{"id": d.id, "title": d.title, "status": d.processing_status, "error": d.processing_error,
                      "passages": d.passages.count(), "verified": d.source_verified,
                      "repeal_status": d.repeal_status} for d in rows])
