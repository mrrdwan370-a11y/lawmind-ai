from django.urls import path
from . import views

urlpatterns = [
    path("", views.documents), path("search/", views.search_in_docs), path("compare/", views.compare_docs),
    path("<int:pk>/", views.detail), path("<int:pk>/download/", views.download), path("<int:pk>/analyze/", views.analyze_doc),
]
