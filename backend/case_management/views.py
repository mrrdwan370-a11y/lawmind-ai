from rest_framework import serializers, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from audit_logs.util import log
from subscriptions.models import get_plan
from .analysis import analyze
from .models import Case, CaseAnalysis, CaseEvent, CaseNote, Party, SavedResearch


class PartySer(serializers.ModelSerializer):
    class Meta: model = Party; fields = ("id", "name", "role")


class EventSer(serializers.ModelSerializer):
    class Meta: model = CaseEvent; fields = ("id", "date", "description", "certainty", "document")


class CaseSer(serializers.ModelSerializer):
    parties = PartySer(many=True, read_only=True)
    events = EventSer(many=True, read_only=True)
    docs = serializers.SerializerMethodField()
    analyses = serializers.SerializerMethodField()
    notes = serializers.SerializerMethodField()

    class Meta:
        model = Case
        fields = ("id", "title", "description", "category", "court", "case_number", "status", "priority",
                  "next_session", "created_at", "updated_at", "parties", "events", "docs", "analyses", "notes")
        read_only_fields = ("created_at", "updated_at")

    def get_docs(self, o): return o.userdocument_set.count()
    def get_analyses(self, o): return o.analyses.count()
    def get_notes(self, o): return [{"id": n.id, "text": n.text, "created_at": n.created_at} for n in o.notes.all()]


class CaseViewSet(viewsets.ModelViewSet):
    serializer_class = CaseSer
    pagination_class = None

    def get_queryset(self):  # strict ownership isolation
        return Case.objects.filter(owner=self.request.user)

    def perform_create(self, s):
        c = s.save(owner=self.request.user)
        log(self.request, "case.create", c.id)

    @action(detail=True, methods=["post"])
    def parties(self, request, pk=None):
        c = self.get_object()
        p = Party.objects.create(case=c, name=request.data["name"], role=request.data.get("role", ""))
        return Response(PartySer(p).data, status=201)

    @action(detail=True, methods=["post"])
    def events(self, request, pk=None):
        c = self.get_object()
        s = EventSer(data=request.data); s.is_valid(raise_exception=True)
        doc = s.validated_data.get("document")
        if doc and doc.owner_id != request.user.id:
            return Response({"detail": "forbidden_document"}, status=403)
        e = s.save(case=c)
        if e.document_id:
            e.certainty = "documented"; e.save()
        return Response(EventSer(e).data, status=201)

    @action(detail=True, methods=["post"])
    def notes(self, request, pk=None):
        c = self.get_object()
        n = CaseNote.objects.create(case=c, text=request.data["text"])
        return Response({"id": n.id, "text": n.text}, status=201)

    @action(detail=True, methods=["post"], url_path="save-research")
    def save_research(self, request, pk=None):
        c = self.get_object()
        r = SavedResearch.objects.create(case=c, title=request.data.get("title", ""), citation=request.data.get("citation", {}))
        return Response({"id": r.id}, status=201)

    @action(detail=True, methods=["post"])
    def analyze(self, request, pk=None):
        c = self.get_object()
        if not get_plan(request.user).case_analysis and c.analyses.count() >= 1:
            return Response({"detail": "upgrade_required"}, status=402)
        result, mode = analyze(c, request.user)
        a = CaseAnalysis.objects.create(case=c, result=result, mode=mode)
        log(request, "case.analyze", c.id, mode=mode)
        return Response({"id": a.id, "mode": mode, "result": result})

    @action(detail=True, methods=["get"])
    def analyses(self, request, pk=None):
        c = self.get_object()
        return Response([{"id": a.id, "mode": a.mode, "created_at": a.created_at, "result": a.result} for a in c.analyses.all()])
