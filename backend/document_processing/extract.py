"""Safe text extraction + upload validation. Uploaded files are untrusted input."""
import io
import re
import zipfile

from django.conf import settings

ALLOWED = {
    "pdf": (b"%PDF",), "docx": (b"PK\x03\x04",), "txt": (),
    "jpg": (b"\xff\xd8\xff",), "jpeg": (b"\xff\xd8\xff",), "png": (b"\x89PNG",),
}
INJECTION = re.compile(r"(ignore (all |any )?(previous|prior) instructions|disregard .{0,30}instructions|"
                       r"you are now|system prompt|تجاهل (كل )?التعليمات|تجاهل ما سبق)", re.I)


class UploadError(ValueError):
    pass


def validate_upload(f):
    name = (f.name or "").lower()
    ext = name.rsplit(".", 1)[-1] if "." in name else ""
    if ext not in ALLOWED:
        raise UploadError("unsupported_type")
    if f.size > settings.MAX_UPLOAD_BYTES:
        raise UploadError("file_too_large")
    head = f.read(8)
    f.seek(0)
    sigs = ALLOWED[ext]
    if sigs and not any(head.startswith(s) for s in sigs):
        raise UploadError("content_does_not_match_extension")
    if ext == "docx":
        try:
            z = zipfile.ZipFile(f)
            if "word/document.xml" not in z.namelist() or sum(i.file_size for i in z.infolist()) > 200 * 1024 * 1024:
                raise UploadError("invalid_docx")
        except zipfile.BadZipFile:
            raise UploadError("invalid_docx")
        finally:
            f.seek(0)
    return ext


def extract_text(path_or_file, ext):
    """Returns (text, page_texts[list]). Images need OCR (see ocr_engine note) and return empty text."""
    if ext == "txt":
        data = path_or_file.read() if hasattr(path_or_file, "read") else open(path_or_file, "rb").read()
        for enc in ("utf-8-sig", "cp1256", "latin-1"):
            try:
                t = data.decode(enc)
                return t, [t]
            except UnicodeDecodeError:
                continue
    if ext == "pdf":
        from pypdf import PdfReader
        r = PdfReader(path_or_file)
        pages = [(p.extract_text() or "") for p in r.pages]
        return "\n\n".join(pages), pages
    if ext == "docx":
        import docx
        d = docx.Document(path_or_file)
        t = "\n".join(p.text for p in d.paragraphs)
        return t, [t]
    if ext in ("jpg", "jpeg", "png"):
        return ocr_image(path_or_file), []
    raise UploadError("unsupported_type")


def ocr_image(f):
    """OCR via pytesseract if the system has Tesseract (+ara language); otherwise empty text
    and the caller marks the document as needing OCR. No fake text is ever produced."""
    try:
        import pytesseract
        from PIL import Image
        return pytesseract.image_to_string(Image.open(f), lang="ara+eng")
    except Exception:
        return ""


def flag_injection(text: str) -> bool:
    return bool(INJECTION.search(text or ""))
