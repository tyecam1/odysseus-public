"""A failed conversion, an empty document and a converted one are told apart."""

import builtins
import zipfile
from types import SimpleNamespace

import pytest

from src import markitdown_runtime as runtime
from src import personal_docs
from src.document_processor import _process_office_document

WORD_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"


def _archive(path, entries):
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, data in entries.items():
            archive.writestr(name, data)
    return str(path)


def _docx(path, text=""):
    body = f"<w:p><w:r><w:t>{text}</w:t></w:r></w:p>" if text else ""
    xml = f'<w:document xmlns:w="{WORD_NS}"><w:body>{body}</w:body></w:document>'
    return _archive(path, {"word/document.xml": xml})


def _install(monkeypatch, *, text="", error=None, local=True):
    """Install a fake converter and return the record of what it was asked."""
    seen = SimpleNamespace(options=[], local=[], generic=[])

    class Fake:
        def __init__(self, **kwargs):
            seen.options.append(kwargs)

        def convert(self, path):
            seen.generic.append(path)
            return SimpleNamespace(text_content="from convert()")

    def convert_local(self, path):
        seen.local.append(path)
        if error:
            raise error
        return SimpleNamespace(text_content=text)

    if local:
        Fake.convert_local = convert_local
    monkeypatch.setattr(runtime, "load_markitdown", lambda: Fake)
    return seen


def _uninstall(monkeypatch):
    real_import = builtins.__import__

    def fake_import(name, *args, **kwargs):
        if name == "markitdown":
            raise ImportError("No module named markitdown")
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", fake_import)


def _chat(path):
    return _process_office_document(path, "report.docx")


def _assert_failed(path, reason_part):
    result = runtime.convert_document(path)
    assert result.status == runtime.FAILED
    assert reason_part in result.reason
    assert result.text == ""
    assert path not in result.reason
    assert runtime.convert_to_markdown(path) is None
    return result


def test_converted_uses_local_method_with_plugins_off(monkeypatch, tmp_path):
    seen = _install(monkeypatch, text="# Report")
    path = _docx(tmp_path / "report.docx")

    assert runtime.convert_document(path) == runtime.ConversionResult(runtime.CONVERTED, text="# Report")
    assert seen.local == [path]
    assert seen.options == [{"enable_plugins": False}]
    assert seen.generic == []
    assert _chat(path) == "\n\n[Document content — report]:\n# Report"


@pytest.mark.parametrize("text", ["", "  \n ", None])
def test_empty_document(monkeypatch, tmp_path, text):
    _install(monkeypatch, text=text)
    path = _docx(tmp_path / "report.docx")

    assert runtime.convert_document(path).status == runtime.EMPTY
    assert runtime.convert_to_markdown(path) == ""
    assert _chat(path) == "\n\n[Attached document: report.docx — no extractable text found.]"


def test_raising_converter_is_a_failure_that_names_no_path(monkeypatch, tmp_path):
    path = _docx(tmp_path / "report.docx")
    _install(monkeypatch, error=ValueError(f"cannot parse {path}"))

    result = _assert_failed(path, "raised an error")
    assert _chat(path) == f"\n\n[Attached document: report.docx — could not be converted: {result.reason}.]"


def test_without_convert_local_fails_and_never_calls_convert(monkeypatch, tmp_path):
    seen = _install(monkeypatch, local=False)
    path = _docx(tmp_path / "report.docx")

    _assert_failed(path, "no local-file method")
    assert "could not be converted" in _chat(path)
    assert seen.generic == []


@pytest.mark.parametrize("name", ["a.docx", "a.pptx", "a.xlsx", "a.epub", "renamed.xls"])
@pytest.mark.parametrize(
    "limit, value, reason",
    [
        ("MAX_ARCHIVE_EXPANDED_BYTES", 99, "size limit"),
        ("MAX_ARCHIVE_ENTRIES", 1, "too many entries"),
        ("MAX_ARCHIVE_DIRECTORY_BYTES", 60, "too many entries"),
    ],
)
def test_archive_over_a_limit_is_refused_before_conversion(monkeypatch, tmp_path, name, limit, value, reason):
    seen = _install(monkeypatch, text="text")
    path = _archive(tmp_path / name, {"one": "x" * 50, "two": "x" * 50})
    monkeypatch.setattr(runtime, limit, value)

    _assert_failed(path, reason)
    assert "could not be converted" in _chat(path)
    assert seen.local == []


def test_archive_at_the_limits_is_converted(monkeypatch, tmp_path):
    _install(monkeypatch, text="text")
    path = _archive(tmp_path / "a.xlsx", {"one": "x" * 50, "two": "x" * 50})
    monkeypatch.setattr(runtime, "MAX_ARCHIVE_EXPANDED_BYTES", 100)
    monkeypatch.setattr(runtime, "MAX_ARCHIVE_ENTRIES", 2)

    assert runtime.convert_document(path).status == runtime.CONVERTED


def test_broken_zip_format_is_refused_but_non_zip_xls_is_converted(monkeypatch, tmp_path):
    seen = _install(monkeypatch, text="cells")
    broken = tmp_path / "a.xlsx"
    broken.write_bytes(b"not an archive")
    legacy = tmp_path / "a.xls"
    legacy.write_bytes(b"\xd0\xcf\x11\xe0 legacy workbook")

    _assert_failed(str(broken), "not a readable archive")
    assert runtime.convert_document(str(legacy)).status == runtime.CONVERTED
    assert seen.local == [str(legacy)]


def test_docx_fallback_converted(monkeypatch, tmp_path):
    _uninstall(monkeypatch)
    path = _docx(tmp_path / "report.docx", "Hello")

    assert runtime.convert_document(path) == runtime.ConversionResult(runtime.CONVERTED, text="Hello")
    assert _chat(path) == "\n\n[Document content — report]:\nHello"


def test_docx_fallback_empty_keeps_install_message(monkeypatch, tmp_path):
    _uninstall(monkeypatch)
    path = _docx(tmp_path / "report.docx")

    assert runtime.convert_document(path).status == runtime.EMPTY
    assert _chat(path) == f"\n\n[Attached document: report.docx — {runtime.MARKITDOWN_MISSING}]"


@pytest.mark.parametrize("entries", [{"other.xml": "<x/>"}, {"word/document.xml": "<broken"}])
def test_docx_fallback_failed_keeps_install_message(monkeypatch, tmp_path, entries):
    _uninstall(monkeypatch)
    path = _archive(tmp_path / "report.docx", entries)

    _assert_failed(path, "could not be read")
    assert _chat(path) == f"\n\n[Attached document: report.docx — {runtime.MARKITDOWN_MISSING}]"


@pytest.mark.parametrize(
    "limit, value", [("MAX_ARCHIVE_EXPANDED_BYTES", 10), ("MAX_ARCHIVE_ENTRIES", 0)]
)
def test_docx_fallback_is_behind_the_limits(monkeypatch, tmp_path, limit, value):
    _uninstall(monkeypatch)
    path = _docx(tmp_path / "report.docx", "Hello")
    monkeypatch.setattr(runtime, limit, value)
    monkeypatch.setattr(runtime, "_extract_docx_native", lambda path: pytest.fail("archive was expanded"))

    _assert_failed(path, "archive")


def test_index_records_failures_only(monkeypatch, tmp_path):
    _docx(tmp_path / "good.docx", "Hello")
    _docx(tmp_path / "blank.docx")
    (tmp_path / "bad.docx").write_bytes(b"not an archive")
    (tmp_path / "note.txt").write_text("plain")
    _uninstall(monkeypatch)

    entries = {e["name"]: e for e in personal_docs.load_personal_index(str(tmp_path))}

    assert entries["bad.docx"]["conversion_error"] == "the file is not a readable archive"
    assert entries["bad.docx"]["chunks"] == []
    assert entries["good.docx"]["chunks"] == ["Hello"]
    for name in ("good.docx", "blank.docx", "note.txt"):
        assert "conversion_error" not in entries[name]
    assert isinstance(personal_docs.extract_office_text(str(tmp_path / "bad.docx")), str)


def test_index_log_summary_counts_failures(monkeypatch, tmp_path, caplog):
    _install(monkeypatch, error=ValueError("bad"))
    _docx(tmp_path / "report.docx")

    with caplog.at_level("INFO", logger=personal_docs.logger.name):
        personal_docs.PersonalDocsManager(str(tmp_path))

    assert "1 could not be converted" in caplog.text
