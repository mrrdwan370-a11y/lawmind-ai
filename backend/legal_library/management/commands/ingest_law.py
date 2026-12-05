import json
from datetime import date
from django.core.management.base import BaseCommand
from legal_library.models import Category, LegalDocument, Passage
from rag_engine.embedding import get_embedder
from rag_engine.text import normalize

NAMES = {"civil": ("القانون المدني", "Civil Law"), "criminal": ("القانون الجنائي", "Criminal Law"), "labor": ("قانون العمل", "Labor Law"),
         "constitution": ("الدستور", "Constitutional Law")}


class Command(BaseCommand):
    help = "Ingest a law from a JSON payload of fetched text (title, source_url, articles[{n,c,t}]). Replaces an existing doc with same title."

    def add_arguments(self, p):
        p.add_argument("path")
        p.add_argument("--constitution", action="store_true")

    def handle(self, path, constitution=False, **k):
        d = json.load(open(path, encoding="utf-8"))
        ar, en = NAMES.get(d["slug"], (d["slug"], d["slug"]))
        cat, _ = Category.objects.get_or_create(slug=d["slug"], defaults=dict(name_ar=ar, name_en=en))
        LegalDocument.objects.filter(title=d["title"]).delete()
        pd = lambda s: date.fromisoformat(s) if s else None
        full = "\n\n".join(f"مادة ({a['n']})\n{a['t']}" for a in d["articles"])
        doc = LegalDocument.objects.create(
            title=d["title"], category=cat, doc_type="constitution" if constitution else "law",
            authority="جمهورية مصر العربية", publication_date=pd(d.get("pub")), effective_date=pd(d.get("eff")),
            amendment_history=d.get("amend", ""), repeal_status="amended", source_url=d["url"], source_id=d.get("sid", ""),
            source_level="secondary", source_verified=False,
            copyright_notice="نص تشريعي منقول حرفيا من موقع قانوني خاص، غير رسمي، ولم تتم مطابقته بالجريدة الرسمية.",
            full_text=full, processing_status="processing", is_demo=False)
        emb = get_embedder()
        batch = []
        for pos, a in enumerate(d["articles"]):
            t = a["t"].strip()
            if not t:
                continue
            batch.append(Passage(document=doc, position=pos, chapter=a.get("c", "")[:200], article_number=a["n"][:40], text=t,
                                 normalized=normalize(t), embedding=emb.embed(t), embedding_model=emb.name))
            if len(batch) >= 200:
                Passage.objects.bulk_create(batch); batch = []
        if batch:
            Passage.objects.bulk_create(batch)
        doc.processing_status = "ready"; doc.save()
        self.stdout.write(f"{d['title']}: {doc.passages.count()} passages, doc id {doc.id}")
