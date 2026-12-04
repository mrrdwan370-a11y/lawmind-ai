from django.conf import settings
from django.db.models import Count
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from legal_library.models import Category, LegalDocument, Passage


@api_view(["GET"])
@permission_classes([AllowAny])
def health(request):
    return Response({"status": "ok", "llm_configured": settings.LLM_PROVIDER != "none" and bool(settings.LLM_API_KEY),
                     "embedding_backend": settings.EMBEDDING_BACKEND})


@api_view(["GET"])
def coverage(request):
    """Honest library coverage: what is actually stored, per category and verification state."""
    cats = []
    for c in Category.objects.all():
        docs = LegalDocument.objects.filter(category=c, processing_status="ready")
        cats.append({"slug": c.slug, "name_ar": c.name_ar, "name_en": c.name_en,
                     "documents": docs.count(), "verified": docs.filter(source_verified=True).count(),
                     "passages": Passage.objects.filter(document__in=docs).count()})
    return Response({"total_documents": LegalDocument.objects.filter(processing_status="ready").count(),
                     "total_passages": Passage.objects.count(), "categories": cats,
                     "note": "Coverage reflects only documents uploaded by administrators."})
