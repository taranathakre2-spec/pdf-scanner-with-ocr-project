from django.contrib import admin
from django.conf import settings
from pathlib import Path
from django.utils.text import slugify
from .models import ScannedDocument
from .ocr import process_document

@admin.register(ScannedDocument)
class ScannedDocumentAdmin(admin.ModelAdmin):
    list_display = ("title", "status", "uploaded_at")
    readonly_fields = ("uploaded_at",)

    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)

        if obj.original_file:
            try:
                output_dir = Path(settings.MEDIA_ROOT) / "searchable" / "generated"
                output_dir.mkdir(parents=True, exist_ok=True)

                output_path = output_dir / f"{obj.pk}_{slugify(obj.title)}.pdf"

                obj.extracted_text = process_document(
                    obj.original_file.path,
                    str(output_path)
                )

                obj.searchable_pdf.name = str(
                    output_path.relative_to(settings.MEDIA_ROOT)
                ).replace("\\", "/")

                obj.status = "complete"
                obj.error_message = ""

            except Exception as e:
                obj.status = "failed"
                obj.error_message = str(e)

            obj.save()