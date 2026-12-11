
"""Optimized image preprocessing, OCR, and searchable PDF creation."""

import os
import tempfile
from pathlib import Path

import cv2
import numpy as np
import pymupdf
import pytesseract

from PIL import Image
from django.conf import settings
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas


# Configurable OCR settings
OCR_DPI = int(os.environ.get("OCR_DPI", "150"))
OCR_CONFIG = os.environ.get("OCR_CONFIG", "--oem 1 --psm 3")

if os.environ.get("TESSERACT_CMD"):
    pytesseract.pytesseract.tesseract_cmd = os.environ["TESSERACT_CMD"]


def preprocess_image(pil_image):
    """Apply lightweight preprocessing for faster OCR."""

    rgb = pil_image.convert("RGB")
    arr = np.array(rgb)

    gray = cv2.cvtColor(arr, cv2.COLOR_RGB2GRAY)

    # Otsu thresholding is faster than heavy denoising.
    _, threshold = cv2.threshold(
        gray,
        0,
        255,
        cv2.THRESH_BINARY + cv2.THRESH_OTSU
    )

    return Image.fromarray(threshold).convert("RGB")


def pdf_pages(path, dpi=OCR_DPI):
    """Render PDF pages at configurable DPI."""

    doc = pymupdf.open(path)

    try:
        scale = dpi / 72

        for page in doc:
            pix = page.get_pixmap(
                matrix=pymupdf.Matrix(scale, scale),
                alpha=False
            )

            image = Image.frombytes(
                "RGB",
                [pix.width, pix.height],
                pix.samples
            )

            yield image

    finally:
        doc.close()


def image_pages(path):
    """Read image files, including multi-frame TIFF."""

    with Image.open(path) as im:
        frame_count = getattr(im, "n_frames", 1)

        for index in range(frame_count):
            im.seek(index)
            yield im.convert("RGB").copy()


def process_document(source_path, output_pdf_path):
    """
    Extract text and create an image-backed searchable PDF.
    """

    suffix = Path(source_path).suffix.lower()

    if suffix == ".pdf":
        pages = pdf_pages(source_path)
    else:
        pages = image_pages(source_path)

    full_text = []

    output_path = Path(output_pdf_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory() as tmpdir:

        page_files = []

        for index, page in enumerate(pages, start=1):

            cleaned = preprocess_image(page)

            text = pytesseract.image_to_string(
                cleaned,
                lang=settings.OCR_LANGUAGE,
                config=OCR_CONFIG
            )

            text = text.strip()

            full_text.append(
                f"--- Page {index} ---\n{text}"
            )

            image_path = os.path.join(
                tmpdir,
                f"page_{index}.png"
            )

            cleaned.save(
                image_path,
                format="PNG",
                compress_level=1
            )

            page_files.append(
                (image_path, cleaned.width, cleaned.height, text)
            )

        if not page_files:
            raise ValueError("No pages found in the uploaded file.")

        pdf = canvas.Canvas(
            str(output_path),
            pageCompression=1
        )

        for image_path, width, height, text in page_files:

            page_width = width * 72 / OCR_DPI
            page_height = height * 72 / OCR_DPI

            pdf.setPageSize((page_width, page_height))

            pdf.drawImage(
                ImageReader(image_path),
                0,
                0,
                width=page_width,
                height=page_height
            )

            # Invisible searchable text layer.
            pdf.saveState()

            text_obj = pdf.beginText(
                0,
                page_height - 12
            )

            text_obj.setFont("Helvetica", 8)
            text_obj.setTextRenderMode(3)

            for line in text.splitlines():
                if line.strip():
                    text_obj.textLine(line[:250])

            pdf.drawText(text_obj)
            pdf.restoreState()
            pdf.showPage()

        pdf.save()

    return "\n\n".join(full_text)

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
