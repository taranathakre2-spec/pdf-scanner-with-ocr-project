from django.db import models

class ScannedDocument(models.Model):
    STATUS_CHOICES = [
        ("processing", "Processing"),
        ("complete", "Complete"),
        ("failed", "Failed"),
    ]
    title = models.CharField(max_length=200)
    original_file = models.FileField(upload_to="uploads/%Y/%m/")
    searchable_pdf = models.FileField(upload_to="searchable/%Y/%m/", blank=True, null=True)
    extracted_text = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="processing")
    error_message = models.TextField(blank=True)
    uploaded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-uploaded_at"]

    def __str__(self):
        return self.title
