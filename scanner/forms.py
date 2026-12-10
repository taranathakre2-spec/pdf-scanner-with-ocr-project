from django import forms
from .models import ScannedDocument

ALLOWED_EXTENSIONS = {".pdf", ".png", ".jpg", ".jpeg", ".tif", ".tiff", ".bmp"}

class DocumentUploadForm(forms.ModelForm):
    class Meta:
        model = ScannedDocument
        fields = ["title", "original_file"]
        widgets = {
            "title": forms.TextInput(attrs={"class": "field", "placeholder": "e.g. College notes"}),
            "original_file": forms.ClearableFileInput(attrs={"class": "field", "accept": ".pdf,.png,.jpg,.jpeg,.tif,.tiff,.bmp"}),
        }

    def clean_original_file(self):
        file = self.cleaned_data["original_file"]
        import os
        ext = os.path.splitext(file.name)[1].lower()
        if ext not in ALLOWED_EXTENSIONS:
            raise forms.ValidationError("Unsupported file type. Upload a PDF or common image file.")
        if file.size > 20 * 1024 * 1024:
            raise forms.ValidationError("File is too large. Maximum size is 20 MB.")
        return file
