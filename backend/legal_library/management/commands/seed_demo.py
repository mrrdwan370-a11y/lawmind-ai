from django.core.management.base import BaseCommand
from legal_library.demo_data import DEMO_TEXT, DEMO_TITLE
from legal_library.models import Category, LegalDocument
from rag_engine.indexing import index_document


class Command(BaseCommand):
    help = "Load a clearly-labelled DEMO document (invented text, not real law) to try the app."

    def handle(self, *a, **k):
        cat, _ = Category.objects.get_or_create(slug="civil", defaults=dict(name_ar="القانون المدني", name_en="Civil Law"))
        d, _ = LegalDocument.objects.get_or_create(title=DEMO_TITLE, defaults=dict(
            category=cat, doc_type="law", authority="DEMO", repeal_status="current", is_demo=True, source_verified=False,
            source_id="demo", full_text=DEMO_TEXT, processing_status="ready", copyright_notice="Invented demo text"))
        d.full_text = DEMO_TEXT; d.processing_status = "ready"; d.save()
        self.stdout.write(f"demo document ready with {index_document(d)} passages")
