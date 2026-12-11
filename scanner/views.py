import os
import tempfile
from pathlib import Path
import pytesseract

# Tesseract OCR configuration
TESSERACT_CMD = os.getenv("TESSERACT_CMD")

if TESSERACT_CMD:
    pytesseract.pytesseract.tesseract_cmd = TESSERACT_CMD
elif os.name == "nt":
    pytesseract.pytesseract.tesseract_cmd = (
        r"C:\Program Files\Tesseract-OCR\tesseract.exe"
    )
    
from django.conf import settings
from django.contrib import messages
from django.db.models import Q
from django.http import Http404, FileResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.text import slugify

from .forms import DocumentUploadForm
from .models import ScannedDocument
from .ocr import process_document


def document_list(request):
    documents = ScannedDocument.objects.all()
    return render(request, "scanner/document_list.html", {"documents": documents, "form": DocumentUploadForm()})


def upload_document(request):
    if request.method != "POST":
        return redirect("home")
    form = DocumentUploadForm(request.POST, request.FILES)
    if not form.is_valid():
        return render(request, "scanner/document_list.html", {
            "documents": ScannedDocument.objects.all(), "form": form
        })
    doc = form.save(commit=False)
    doc.status = "processing"
    doc.save()
    try:
        source_path = doc.original_file.path
        output_dir = Path(settings.MEDIA_ROOT) / "searchable" / "generated"
        output_dir.mkdir(parents=True, exist_ok=True)
        output_path = output_dir / f"{doc.pk}_{slugify(doc.title) or 'document'}.pdf"
        doc.extracted_text = process_document(source_path, str(output_path))
        # Store output in the model's FileField, under MEDIA_ROOT.
        relative_path = output_path.relative_to(settings.MEDIA_ROOT)
        doc.searchable_pdf.name = str(relative_path).replace(os.sep, "/")
        doc.status = "complete"
        doc.error_message = ""
        doc.save()
        messages.success(request, "Document processed successfully.")
        return redirect("document_detail", pk=doc.pk)
    except Exception as exc:
        doc.status = "failed"
        doc.error_message = str(exc)
        doc.save(update_fields=["status", "error_message"])
        messages.error(request, f"Processing failed: {exc}")
        return redirect("document_detail", pk=doc.pk)


def document_detail(request, pk):
    doc = get_object_or_404(ScannedDocument, pk=pk)
    return render(request, "scanner/document_detail.html", {"doc": doc})


def delete_document(request, pk):
    doc = get_object_or_404(ScannedDocument, pk=pk)
    if request.method == "POST":
        doc.delete()
        messages.success(request, "Document deleted.")
        return redirect("home")
    return render(request, "scanner/confirm_delete.html", {"doc": doc})


def search_documents(request):
    query = request.GET.get("q", "").strip()
    documents = ScannedDocument.objects.none()
    if query:
        documents = ScannedDocument.objects.filter(
            Q(title__icontains=query) | Q(extracted_text__icontains=query)
        )
    return render(request, "scanner/search_results.html", {"query": query, "documents": documents})


def download_pdf(request, pk):
    doc = get_object_or_404(ScannedDocument, pk=pk)

    if not doc.searchable_pdf:
        raise Http404("Searchable PDF is not available.")

    try:
        if not doc.searchable_pdf.storage.exists(doc.searchable_pdf.name):
            raise Http404("PDF file is missing from storage.")

        response = FileResponse(
            doc.searchable_pdf.open("rb"),
            as_attachment=True,
            filename=f"{doc.title}.pdf"
        )
        return response

    except FileNotFoundError:
        raise Http404("PDF file not found.")
