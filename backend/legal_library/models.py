from django.conf import settings
from django.db import models


class Category(models.Model):
    slug = models.SlugField(unique=True)
    name_ar = models.CharField(max_length=120)
    name_en = models.CharField(max_length=120)
    order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["order", "id"]
        verbose_name_plural = "categories"

    @property
    def name(self):
        return self.name_en

    def __str__(self):
        return self.name_en


class LegalDocument(models.Model):
    TYPES = [("law", "Law"), ("regulation", "Regulation"), ("decree", "Decree"), ("constitution", "Constitution"),
             ("judgment", "Judgment"), ("principle", "Judicial principle"), ("book", "Book"),
             ("research", "Research"), ("other", "Other")]
    REPEAL = [("current", "Current"), ("amended", "Amended"), ("repealed", "Repealed"), ("unknown", "Unknown")]
    STATUS = [("pending", "Pending"), ("processing", "Processing"), ("ready", "Ready"), ("failed", "Failed")]
    SOURCE_LEVEL = [("official", "Official full text"), ("secondary", "Secondary summary"), ("unknown", "Unknown")]

    title = models.CharField(max_length=300)
    category = models.ForeignKey(Category, null=True, on_delete=models.SET_NULL, related_name="documents")
    jurisdiction = models.CharField(max_length=10, default="EG", db_index=True)
    doc_type = models.CharField(max_length=20, choices=TYPES, default="law")
    authority = models.CharField("author or issuing authority / court", max_length=200, blank=True)
    publication_date = models.DateField(null=True, blank=True)
    effective_date = models.DateField(null=True, blank=True)
    amendment_history = models.TextField(blank=True)
    repeal_status = models.CharField(max_length=10, choices=REPEAL, default="unknown")
    supersedes = models.ForeignKey("self", null=True, blank=True, on_delete=models.SET_NULL, related_name="superseded_by")
    source_url = models.URLField(blank=True)
    source_id = models.CharField("official source identifier (e.g. gazette no.)", max_length=200, blank=True)
    source_level = models.CharField(max_length=10, choices=SOURCE_LEVEL, default="unknown")
    source_verified = models.BooleanField(default=False)
    verified_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    copyright_notice = models.TextField("copyright and usage permissions", blank=True)
    downloadable = models.BooleanField(default=False)
    file = models.FileField(upload_to="library/", blank=True)
    full_text = models.TextField(blank=True)
    page_count = models.PositiveIntegerField(default=0)
    processing_status = models.CharField(max_length=12, choices=STATUS, default="pending", db_index=True)
    processing_error = models.TextField(blank=True)
    uploaded_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name="+")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    is_demo = models.BooleanField(default=False)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.title


class Passage(models.Model):
    """One searchable unit (a legal article or text chunk) with stored citation metadata."""
    document = models.ForeignKey(LegalDocument, on_delete=models.CASCADE, related_name="passages")
    position = models.PositiveIntegerField()
    chapter = models.CharField(max_length=200, blank=True)
    article_number = models.CharField(max_length=40, blank=True, db_index=True)
    page = models.PositiveIntegerField(null=True, blank=True)
    text = models.TextField()
    normalized = models.TextField(blank=True)
    embedding = models.JSONField(default=dict, blank=True)
    embedding_model = models.CharField(max_length=40, blank=True)

    class Meta:
        ordering = ["document_id", "position"]


class Bookmark(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="bookmarks")
    passage = models.ForeignKey(Passage, on_delete=models.CASCADE)
    note = models.TextField(blank=True)
    highlight = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("user", "passage")
        ordering = ["-created_at"]


class RecentlyOpened(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    document = models.ForeignKey(LegalDocument, on_delete=models.CASCADE)
    opened_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ("user", "document")
        ordering = ["-opened_at"]


class SearchLog(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL)
    query = models.CharField(max_length=300)
    results = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
