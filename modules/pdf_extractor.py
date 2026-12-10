"""
PDF Extraction Module
---------------------
Validates uploaded PDF files (extension, size, magic bytes) and extracts clean
text using PyMuPDF (fitz). Handles corrupted, encrypted, and scanned/empty PDFs
with clear error messages.
"""

import os
import re
import fitz  # PyMuPDF


MAX_FILE_SIZE_MB = 5
MAX_FILE_SIZE_BYTES = MAX_FILE_SIZE_MB * 1024 * 1024
ALLOWED_EXTENSIONS = {"pdf"}


class PDFValidationError(Exception):
    """Raised when an uploaded file fails validation checks."""


class PDFExtractionError(Exception):
    """Raised when text cannot be extracted from a PDF file."""


def is_allowed_extension(filename: str) -> bool:
    """Check whether the filename has a .pdf extension."""
    if not filename or "." not in filename:
        return False
    ext = filename.rsplit(".", 1)[1].lower()
    return ext in ALLOWED_EXTENSIONS


def validate_pdf_stream(file_storage, max_size_bytes: int = MAX_FILE_SIZE_BYTES) -> None:
    """
    Validate a Werkzeug FileStorage object before saving or processing.

    Checks:
    1. A file was actually provided.
    2. Filename ends with .pdf.
    3. File size is non-empty and within max_size_bytes.
    4. File header begins with '%PDF-' magic bytes.
    """
    if file_storage is None or not file_storage.filename:
        raise PDFValidationError("No resume file was selected. Please upload a PDF file.")

    if not is_allowed_extension(file_storage.filename):
        raise PDFValidationError(
            "Invalid file format. Only PDF (.pdf) files are supported."
        )

    stream = file_storage.stream
    current_pos = stream.tell()
    stream.seek(0, os.SEEK_END)
    file_size = stream.tell()
    stream.seek(0)

    if file_size == 0:
        stream.seek(current_pos)
        raise PDFValidationError("The uploaded PDF file is empty (0 bytes).")

    if file_size > max_size_bytes:
        stream.seek(current_pos)
        max_mb = max_size_bytes // (1024 * 1024)
        raise PDFValidationError(
            f"File is too large ({file_size / (1024 * 1024):.2f} MB). "
            f"Maximum allowed size is {max_mb} MB."
        )

    header = stream.read(5)
    stream.seek(current_pos)
    if header != b"%PDF-":
        raise PDFValidationError(
            "The uploaded file does not appear to be a valid PDF document."
        )


def clean_extracted_text(raw_text: str) -> str:
    """
    Normalize extracted PDF text while preserving meaningful line breaks.

    - Converts Windows/Mac line endings to '\n'
    - Collapses multiple spaces/tabs on a line into a single space
    - Collapses 3+ consecutive newlines into 2 newlines
    """
    text = raw_text.replace("\r\n", "\n").replace("\r", "\n")
    lines = [re.sub(r"[ \t]+", " ", line).strip() for line in text.split("\n")]
    cleaned = "\n".join(lines)
    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned)
    return cleaned.strip()


def extract_text_from_pdf(file_path: str) -> dict:
    """
    Extract text and basic page metadata from a PDF file on disk.

    Returns:
        dict with keys:
        - text (str): Cleaned full text extracted from all pages.
        - page_count (int): Number of pages in the PDF.
        - word_count (int): Approximate word count.
    """
    if not os.path.exists(file_path):
        raise PDFExtractionError("Uploaded file could not be located for processing.")

    try:
        doc = fitz.open(file_path)
    except Exception as exc:
        raise PDFExtractionError(
            "Could not open the PDF file. It may be corrupted or unsupported."
        ) from exc

    try:
        if doc.is_encrypted:
            raise PDFExtractionError(
                "This PDF is password-protected. Please upload an unlocked PDF resume."
            )

        page_count = len(doc)
        if page_count == 0:
            raise PDFExtractionError("The uploaded PDF contains zero pages.")

        pages_text = []
        for page in doc:
            page_text = page.get_text("text") or ""
            if page_text.strip():
                pages_text.append(page_text)

        combined_text = clean_extracted_text("\n\n".join(pages_text))
        if len(combined_text) < 30:
            raise PDFExtractionError(
                "No readable text was found in this PDF. It may be a scanned "
                "image-only PDF. Please export your resume as a text-based PDF."
            )

        word_count = len(combined_text.split())
        return {
            "text": combined_text,
            "page_count": page_count,
            "word_count": word_count,
        }
    finally:
        doc.close()
