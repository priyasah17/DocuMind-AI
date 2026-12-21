"""Extract text from PDFs, using OCR only for scanned pages.

OCR libraries are imported lazily (only when a page actually has no
selectable text) and pages are rendered at a lower scale than before, both
to keep memory use down on small instances.
"""

import gc
import shutil
from pathlib import Path

import pymupdf

# 1.5x (~108 DPI) is enough for Tesseract and uses ~44% less memory than
# the previous 2x rendering.
OCR_SCALE = 1.5


def _ocr_page(page):
    import pytesseract
    from PIL import Image

    tesseract_path = shutil.which("tesseract")
    if tesseract_path:
        pytesseract.pytesseract.tesseract_cmd = tesseract_path

    pix = page.get_pixmap(
        matrix=pymupdf.Matrix(OCR_SCALE, OCR_SCALE),
        alpha=False,
    )
    try:
        image = Image.frombytes(
            "RGB",
            [pix.width, pix.height],
            pix.samples,
        )
        try:
            return pytesseract.image_to_string(image, lang="eng").strip()
        finally:
            image.close()
    finally:
        del pix
        gc.collect()


def extract_text_from_pdf(pdf_path):
    """
    Extract text from ordinary PDFs.
    If a page has no selectable text, use OCR to read its image.
    Returns one dictionary per page.
    """
    path = Path(pdf_path)
    if not path.exists():
        raise FileNotFoundError(f"PDF not found: {pdf_path}")

    extracted_pages = []
    with pymupdf.open(pdf_path) as pdf:
        for page_number, page in enumerate(pdf, start=1):
            text = page.get_text("text").strip()
            if not text:
                text = _ocr_page(page)
            extracted_pages.append(
                {
                    "page_number": page_number,
                    "content": text,
                }
            )
    return extracted_pages
