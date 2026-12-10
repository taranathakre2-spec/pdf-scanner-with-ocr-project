"""Image preprocessing, OCR, and searchable PDF creation."""
import os
import tempfile
from pathlib import Path

import cv2
import pymupdf
import numpy as np
import pytesseract
from django.conf import settings
from PIL import Image
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas

if os.environ.get("TESSERACT_CMD"):
    pytesseract.pytesseract.tesseract_cmd = os.environ["TESSERACT_CMD"]


def preprocess_image(pil_image):
    """Return a cleaned RGB PIL image suitable for OCR."""
    rgb = pil_image.convert("RGB")
    arr = np.array(rgb)
    gray = cv2.cvtColor(arr, cv2.COLOR_RGB2GRAY)
    gray = cv2.fastNlMeansDenoising(gray, None, 10, 7, 21)
    # Adaptive threshold often improves scanned paper; keep grayscale if it harms image.
    thresh = cv2.adaptiveThreshold(
        gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 31, 11
    )
    return Image.fromarray(thresh).convert("RGB")


def pdf_pages(path, dpi=180):
    doc = pymupdf.open(path)
    try:
        for page in doc:
            pix = page.get_pixmap(matrix=pymupdf.Matrix(dpi / 72, dpi / 72), alpha=False)
            image = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
            yield image
    finally:
        doc.close()


def image_pages(path):
    with Image.open(path) as im:
        # Handle animated/multi-frame TIFF too.
        n = getattr(im, "n_frames", 1)
        for i in range(n):
            im.seek(i)
            yield im.convert("RGB").copy()


def process_document(source_path, output_pdf_path):
    """OCR source file and create an image-backed PDF with an invisible searchable text layer."""
    suffix = Path(source_path).suffix.lower()
    pages = pdf_pages(source_path) if suffix == ".pdf" else image_pages(source_path)
    full_text = []
    with tempfile.TemporaryDirectory() as tmpdir:
        page_files = []
        page_texts = []
        for idx, page in enumerate(pages, start=1):
            cleaned = preprocess_image(page)
            text = pytesseract.image_to_string(cleaned, lang=settings.OCR_LANGUAGE)
            page_texts.append(text.strip())
            full_text.append(f"--- Page {idx} ---\n{text.strip()}")
            img_path = os.path.join(tmpdir, f"page_{idx}.png")
            cleaned.save(img_path, "PNG")
            page_files.append((img_path, cleaned.width, cleaned.height, text))

        if not page_files:
            raise ValueError("No pages found in the uploaded file.")

        # Create a PDF with page images plus an invisible text layer, enabling text selection/search.
        pdf = canvas.Canvas(output_pdf_path, pageCompression=1)
        for img_path, width, height, text in page_files:
            page_w = width * 72 / 180
            page_h = height * 72 / 180
            pdf.setPageSize((page_w, page_h))
            pdf.drawImage(ImageReader(img_path), 0, 0, width=page_w, height=page_h)
            # ReportLab text render mode 3 means invisible glyphs but searchable text.
            pdf.saveState()
            text_obj = pdf.beginText(0, page_h - 12)
            text_obj.setFont("Helvetica", 8)
            text_obj.setTextRenderMode(3)
            # Keep a simple text layer at the top; extracted OCR text remains stored separately.
            for line in text.splitlines():
                if line.strip():
                    text_obj.textLine(line[:250])
            pdf.drawText(text_obj)
            pdf.restoreState()
            pdf.showPage()
        pdf.save()
    return "\n\n".join(full_text)
