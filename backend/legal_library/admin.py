from django.contrib import admin
from .models import Bookmark, Category, LegalDocument, Passage, SearchLog

admin.site.register(Category)
admin.site.register(Bookmark)
admin.site.register(SearchLog)


@admin.register(LegalDocument)
class DocAdmin(admin.ModelAdmin):
    list_display = ("title", "category", "doc_type", "repeal_status", "source_verified", "processing_status")
    list_filter = ("category", "repeal_status", "source_verified", "processing_status", "jurisdiction")
    search_fields = ("title", "authority")


@admin.register(Passage)
class PassageAdmin(admin.ModelAdmin):
    list_display = ("document", "article_number", "page")
    exclude = ("embedding",)
