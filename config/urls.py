
from django.contrib import admin
from django.urls import path
from django.conf import settings
from django.conf.urls.static import static
from scanner import views

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", views.document_list, name="home"),
    path("upload/", views.upload_document, name="upload"),

    # Document detail page
    path("documents/<int:pk>/", views.document_detail, name="document_detail"),

    # Download searchable PDF
    path(
        "documents/<int:pk>/download/",
        views.download_pdf,
        name="download_pdf"
    ),

    # Delete document
    path("documents/<int:pk>/delete/", views.delete_document, name="delete_document"),

    path("search/", views.search_documents, name="search"),
]

if settings.DEBUG:
    urlpatterns += static(
        settings.MEDIA_URL,
        document_root=settings.MEDIA_ROOT
    )
