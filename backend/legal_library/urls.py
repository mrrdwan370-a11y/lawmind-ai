from django.urls import path
from rag_engine.views import coverage
from . import views

urlpatterns = [
    path("categories/", views.categories),
    path("documents/", views.documents),
    path("documents/<int:pk>/", views.document_detail),
    path("search/", views.search),
    path("recent-searches/", views.recent_searches),
    path("recent-documents/", views.recent_documents),
    path("bookmarks/", views.bookmarks),
    path("bookmarks/<int:pk>/", views.bookmark_delete),
    path("coverage/", coverage),
    path("admin/upload/", views.upload),
    path("admin/verify/<int:pk>/", views.verify),
    path("admin/pipeline/", views.pipeline),
]
