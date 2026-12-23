"""Helpers for the optional markitdown document-extraction dependency.

markitdown (MIT, Microsoft) converts Office/EPUB documents to Markdown, which is
more token-efficient and model-legible than a raw text dump. It is **optional**:
install with `pip install -r requirements-optional.txt`. When absent, callers
degrade gracefully (chat shows a hint; the RAG indexer skips the file) — the MIT
core never hard-depends on it. Mirrors the optional-dependency pattern in
`src/pdf_runtime.py`.
"""

import logging
import os
import zipfile
from dataclasses import dataclass

logger = logging.getLogger(__name__)

MARKITDOWN_MISSING = (
    "Office/EPUB document extraction requires markitdown. Install optional "
    "dependencies with `pip install -r requirements-optional.txt`."
)

# Formats routed through markitdown. PDFs stay on pypdf (src/document_processor
# and src/personal_docs); plain text/code/csv/json/markdown/html stay on the
# cheaper built-in text path. These are the formats currently dropped entirely.
MARKITDOWN_EXTS = frozenset({".docx", ".pptx", ".xlsx", ".xls", ".epub"})
_ZIP_EXTS = frozenset({".docx", ".pptx", ".xlsx", ".epub"})

# Limits on what a zip archive declares in its own directory. The byte limit on
# the directory itself bounds how much is loaded just to count the entries.
MAX_ARCHIVE_EXPANDED_BYTES = 200 * 1024 * 1024
MAX_ARCHIVE_ENTRIES = 10_000
MAX_ARCHIVE_DIRECTORY_BYTES = 4 * 1024 * 1024

CONVERTED = "converted"
EMPTY = "empty"
FAILED = "failed"


@dataclass(frozen=True)
class ConversionResult:
    """Outcome of one conversion. ``reason`` is set on failure and names no path."""

    status: str  # CONVERTED, EMPTY or FAILED
    text: str = ""
    reason: str = ""


def is_markitdown_format(path: str) -> bool:
    """True if the file extension is one we route through markitdown."""
    if not isinstance(path, str):
        return False
    return os.path.splitext(path)[1].lower() in MARKITDOWN_EXTS


def load_markitdown():
    """Return the MarkItDown class, or raise a user-facing setup hint."""
    try:
        from markitdown import MarkItDown  # optional dependency
    except ImportError as exc:
        raise RuntimeError(MARKITDOWN_MISSING) from exc
    return MarkItDown


def _extract_docx_native(path: str) -> str | None:
    """Pure-Python .docx text extractor — no external deps.

    A .docx file is just a zip of XML. The body prose lives in <w:t> runs
    inside <w:p> paragraphs. Iterating with ElementTree (rather than
    re.findall) keeps paragraph breaks intact and lets the XML parser handle
    namespaces + entity unescaping. Loses tables, footnotes, images and
    list bullets — keeps ~95% of "summarize this doc" content, which is the
    case people hit when markitdown isn't installed.

    Returns ``""`` for a document with no text and ``None`` if it can't be read.
    """
    import xml.etree.ElementTree as ET

    ns = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
    try:
        with zipfile.ZipFile(path) as z:
            xml_bytes = z.read("word/document.xml")
    except (zipfile.BadZipFile, KeyError, OSError):
        return None
    try:
        root = ET.fromstring(xml_bytes)
    except ET.ParseError:
        return None
    paragraphs: list[str] = []
    for para in root.iter(f"{ns}p"):
        runs = [t.text or "" for t in para.iter(f"{ns}t")]
        line = "".join(runs).strip()
        if line:
            paragraphs.append(line)
    return "\n\n".join(paragraphs)


def _archive_refusal(path: str) -> str | None:
    """Why a document must not be expanded, or ``None`` to go ahead.

    Checks any file that is a zip by content, so renaming an archive to ``.xls``
    does not skip the limits. Nothing is decompressed here.
    """
    try:
        with open(path, "rb") as fp:
            # The same end record ZipFile parses, read first so that an oversized
            # directory is refused before it is loaded.
            end_record = zipfile._EndRecData(fp)
            if end_record:
                if end_record[zipfile._ECD_SIZE] > MAX_ARCHIVE_DIRECTORY_BYTES:
                    return "the archive has too many entries"
                with zipfile.ZipFile(fp) as archive:
                    expanded = 0
                    for count, info in enumerate(archive.infolist(), start=1):
                        if count > MAX_ARCHIVE_ENTRIES:
                            return "the archive has too many entries"
                        expanded += info.file_size
                        if expanded > MAX_ARCHIVE_EXPANDED_BYTES:
                            return "the archive expands beyond the size limit"
                return None
    except Exception as e:
        logger.warning("could not read the archive directory of %s: %s", path, e)
    if os.path.splitext(path)[1].lower() in _ZIP_EXTS:
        return "the file is not a readable archive"
    return None


def _result_from_text(text: str | None) -> ConversionResult:
    if text and text.strip():
        return ConversionResult(CONVERTED, text=text)
    return ConversionResult(EMPTY)


def _failed(path: str, reason: str) -> ConversionResult:
    logger.warning("could not convert %s: %s", path, reason)
    return ConversionResult(FAILED, reason=reason)


def convert_document(path: str) -> ConversionResult:
    """Convert a local document to Markdown text. Never raises.

    Only the converter's local-file method is used, with plugins off.

    Fallback: when markitdown isn't installed and the file is a .docx, run
    the bundled pure-Python extractor so the most common case (Word docs)
    works out of the box. Other Office/EPUB formats still need markitdown.
    """
    if not isinstance(path, str):
        return _failed(path, "the file path is not valid")
    try:
        markitdown_cls = load_markitdown()
    except RuntimeError:
        markitdown_cls = None
        if not path.lower().endswith(".docx"):
            return _failed(path, "the converter is not installed")

    refusal = _archive_refusal(path)
    if refusal:
        return _failed(path, refusal)

    try:
        if markitdown_cls is None:
            text = _extract_docx_native(path)
            if text is None:
                return _failed(path, "the document could not be read")
            logger.info(
                "markitdown not installed — used native .docx extractor for %s",
                path,
            )
            return _result_from_text(text)

        converter = markitdown_cls(enable_plugins=False)
        convert_local = getattr(converter, "convert_local", None)
        if convert_local is None:
            # Never fall back to convert(), which also fetches URIs.
            return _failed(path, "the installed converter has no local-file method")
        result = convert_local(path)
        text = getattr(result, "text_content", None)
        if text is None:
            text = getattr(result, "markdown", None)
        return _result_from_text(text)
    except Exception as e:
        logger.warning("conversion error for %s: %s", path, e)
        return _failed(path, "the converter raised an error")


def convert_to_markdown(path: str) -> str | None:
    """Text of :func:`convert_document`: ``""`` if empty, ``None`` if it failed."""
    result = convert_document(path)
    return None if result.status == FAILED else result.text
