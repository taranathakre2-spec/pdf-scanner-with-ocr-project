# PDF Scanner with OCR — Django Project

A starter-ready Django web app to upload images/PDFs, scan and clean image pages with OpenCV,
extract searchable text with OCR (Tesseract), create searchable PDFs, and search saved OCR text.

## Features
- Upload JPG, JPEG, PNG, TIFF, BMP, or PDF files
- OpenCV image cleanup: grayscale, denoise, threshold, deskew approximation
- OCR text extraction with Tesseract
- Generate searchable PDF output for uploaded images and PDFs
- Store uploaded file, extracted text, and searchable PDF in SQLite-backed Django models
- Browse documents and search extracted text
- Admin interface for document records

## Requirements
- Python 3.10+
- Tesseract OCR installed separately (required by `pytesseract`)
- Windows, macOS, or Linux

## Setup (Windows)
1. Install Python 3.10+ and tick **Add Python to PATH**.
2. Install Tesseract OCR for Windows. After installation, note the executable path, commonly:
   `C:\\Program Files\\Tesseract-OCR\\tesseract.exe`
3. Open a terminal in this project folder:
   ```bash
   python -m venv venv
   venv\\Scripts\\activate
   pip install -r requirements.txt
   ```
4. If Tesseract is not on PATH, set it before starting Django:
   ```powershell
   $env:TESSERACT_CMD="C:\\Program Files\\Tesseract-OCR\\tesseract.exe"
   ```
5. Create database tables and an admin user:
   ```bash
   python manage.py migrate
   python manage.py createsuperuser
   ```
6. Start the server:
   ```bash
   python manage.py runserver
   ```
7. Open `http://127.0.0.1:8000/`. Admin is at `/admin/`.

## Setup (Linux / Ubuntu)
```bash
sudo apt update
sudo apt install tesseract-ocr
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

## How to use
1. Upload an image or PDF from the home page.
2. Wait while OCR runs; multi-page PDFs may take longer.
3. Open the document detail page to view extracted text and download the searchable PDF.
4. Use the search box to find words in extracted OCR text.

## Notes / limitations
- OCR accuracy depends on image quality, language packs, rotation, handwriting, and scan resolution.
- For non-English OCR, install the corresponding Tesseract language data and choose a supported language in `OCR_LANGUAGE`.
- Large PDFs can take time and memory. This demo processes documents synchronously; for production, use a background task queue.
- This is a learning project. Add authentication, upload quotas, malware scanning, and private storage before public deployment.
