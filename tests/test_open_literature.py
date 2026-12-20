"""Offline tests for the public API contract and the local Zotero boundary."""

from collections import deque
from datetime import datetime, timedelta, timezone
from hashlib import sha256
from http.client import HTTPResponse
from io import BytesIO
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from threading import Event
import unittest
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

from src import open_literature as literature


def crossref(rows, total=None):
    return {"status": "ok", "message-type": "work-list", "message": {
        "total-results": len(rows) if total is None else total, "items": rows,
    }}


def europe_pmc(rows, total=None):
    return {"hitCount": len(rows) if total is None else total, "resultList": {"result": rows}}


class FakeHTTPS:
    def __init__(self, replies):
        self.replies = deque(replies)
        self.requests = []

    def __call__(self, host, *, timeout):
        reply = self.replies.popleft()
        requests = self.requests

        class Connection:
            sock = None

            def connect(self):
                if isinstance(reply, Exception):
                    raise reply
                self.sock = self

            def request(self, method, target, headers):
                requests.append((host, method, target, headers, timeout))

            def getresponse(self):
                status, body, headers = reply
                if isinstance(body, dict):
                    body = json.dumps(body).encode()
                lines = {"Content-Length": len(body), **headers}
                prefix = f"HTTP/1.1 {status} Fixture\r\n" + "".join(
                    f"{key}: {value}\r\n" for key, value in lines.items())
                response = HTTPResponse(self)
                self.stream.write(prefix.encode() + b"\r\n" + body)
                self.stream.seek(0)
                response.begin()
                return response

            def makefile(self, mode):
                self.stream = BytesIO()
                return self.stream

            def close(self):
                pass

        return Connection()


class OpenLiteratureTests(unittest.TestCase):
    def setUp(self):
        patcher = patch.object(literature, "HTTPSConnection", autospec=True)
        self.network = patcher.start()
        # An unexpected request fails without making a real network connection.
        self.network.side_effect = OSError
        self.addCleanup(patcher.stop)

    def replies(self, *payloads):
        replies = [payload if isinstance(payload, (tuple, Exception)) else (200, payload, {})
                   for payload in payloads]
        network = FakeHTTPS(replies)
        self.network.side_effect = network
        return network

    def test_search_deduplicates_doi_and_preserves_provider_identifiers(self):
        network = self.replies(
            crossref([{"DOI": "10.1234/FIXTURE", "title": [" Fixture   trial "],
                       "published": {"date-parts": [[2024, 1]]}}], total=10),
            europe_pmc([{"id": "1234", "source": "MED", "doi": "https://doi.org/10.1234/Fixture",
                         "pmcid": "PMC1234", "title": "Fixture trial.", "isOpenAccess": "Y",
                         "pubYear": "2024", "url": "https://example.invalid/private"}]),
        )
        asked = '  trial & rows=25 # café?  '
        report = literature.open_literature("search", asked, public=True, limit=1)
        self.assertEqual((report["status"], report["count"]), ("ok", 1))
        self.assertEqual((report["asked_query"], report["public_query"]), (asked, asked.strip()))
        self.assertEqual(datetime.fromisoformat(report["utc"]).utcoffset(), timedelta(0))
        first, second = report["sources"]
        self.assertEqual((first["matched_count"], first["count"], first["truncated"]), (10, 1, True))
        self.assertEqual((second["matched_count"], second["count"], second["truncated"]), (1, 1, False))
        [result] = report["results"]
        self.assertEqual(result["doi"], "10.1234/fixture")
        self.assertEqual(result["landing_url"], "https://doi.org/10.1234/fixture")
        self.assertEqual((result["title"], result["year"]), ("Fixture trial", 2024))
        self.assertEqual(result["evidence_tier"], "metadata")
        self.assertNotIn("sections", result)
        self.assertEqual(report["content_trust"], "untrusted")
        self.assertEqual([p["provider"] for p in result["provenance"]], ["crossref", "europe_pmc"])
        self.assertEqual(result["provenance"][1]["identifiers"]["pmcid"], "PMC1234")
        self.assertTrue(result["provenance"][1]["open_access_reported"])

        self.assertEqual([request[0] for request in network.requests], ["api.crossref.org", "www.ebi.ac.uk"])
        for request, query_key, limit_key in zip(network.requests, ("query.bibliographic", "query"),
                                                 ("rows", "pageSize")):
            _, method, target, headers, timeout = request
            parsed = urlsplit(target)
            params = parse_qs(parsed.query)
            self.assertEqual((method, parsed.netloc, parsed.fragment), ("GET", "", ""))
            self.assertEqual(params[query_key], [asked.strip()])
            self.assertEqual(params[limit_key], ["1"])
            self.assertNotIn("mailto", params)
            self.assertEqual(set(headers), {"Accept", "Accept-Encoding", "User-Agent"})
            self.assertEqual(timeout, 8)

    def test_no_hits_are_distinct_from_failed_empty_or_incomplete_sources(self):
        for bad, error in [
            (b"", "empty_response"), (b"<html>unavailable</html>", "malformed_response"),
            ({"error": "temporarily unavailable"}, "malformed_response"),
            (OSError(), "transport_error"), (TimeoutError(), "timeout"),
            ((503, b"", {}), "http_503"),
            ({"hitCount": 2, "resultList": {"result": []}}, "incomplete_page"),
            ({"hitCount": True}, "malformed_response"),
        ]:
            with self.subTest(error=error):
                self.replies(crossref([]), bad)
                report = literature.open_literature("search", "fixture", public=True)
                self.assertEqual((report["status"], report["count"]), ("partial", 0))
                self.assertEqual([source["status"] for source in report["sources"]], ["no_matches", "error"])
                self.assertEqual(report["sources"][1]["error"], error)
        self.replies(crossref([]), europe_pmc([]))
        self.assertEqual(literature.open_literature("search", "fixture", public=True)["status"], "no_matches")
        self.replies(b"", (429, b"", {}))
        self.assertEqual(literature.open_literature("search", "fixture", public=True)["status"], "error")

    def test_partial_records_and_distinct_dois_survive(self):
        self.replies(crossref([{"DOI": "10.1234/version1", "title": ["Fixture"]},
                               {"DOI": "10.1234/version2", "title": ["Fixture"]},
                               None]))
        report = literature.open_literature("search", "fixture", provider="crossref", public=True)
        self.assertEqual((report["status"], report["count"]), ("partial", 2))
        [source] = report["sources"]
        self.assertEqual((source["error"], source["matched_count"]), ("malformed_records", 3))

    def test_lookup_encodes_doi_path_and_limits_deposited_references(self):
        row = {"DOI": "10.1234/Foo?bar#baz", "title": ["Test"],
               "issued": {"date-parts": [[2009]]}, "reference-count": 2,
               "reference": [{"DOI": "doi:10.4321/REF", "year": "2008"}, {"key": "r2"}]}
        network = self.replies({"status": "ok", "message-type": "work", "message": row})
        result = literature.open_literature("doi", "https://doi.org/10.1234/Foo%3Fbar%23baz",
                                            public=True, limit=1)["results"][0]
        self.assertEqual(result["doi"], "10.1234/foo?bar#baz")
        self.assertEqual(result["year"], 2009)
        self.assertEqual(result["reference_count"], 2)
        self.assertTrue(result["references_truncated"])
        self.assertEqual([ref["doi"] for ref in result["references"]], ["10.4321/ref"])
        self.assertEqual(network.requests[0][2], "/works/10.1234/foo%3Fbar%23baz")

        row.pop("reference")
        self.replies({"status": "ok", "message-type": "work", "message": row})
        report = literature.open_literature("doi", "10.1234/foo?bar#baz", public=True)
        self.assertEqual(report["status"], "partial")
        self.assertEqual(report["results"][0]["references_status"], "partial")

    def test_citations_and_full_text_use_distinct_evidence_tiers(self):
        xml = b"""<?xml version="1.0" encoding="UTF-8"?>
            <!DOCTYPE article SYSTEM "https://example.invalid/jats.dtd">
            <article xmlns="urn:fixture">
              <front><article-meta><article-id pub-id-type="pmc">1234</article-id>
              <title-group><article-title>Synthetic <italic>study</italic></article-title></title-group>
              <pub-date><year>2024</year></pub-date></article-meta></front>
              <body><sec id="m1" sec-type="methods"><title>Methods</title>
              <p>Design <italic>details</italic>.</p><sec><title>Sampling</title><p>Nested detail.</p></sec>
              </sec><sec id="r1"><title>Results</title><p>Result.</p></sec></body>
            </article>"""
        network = self.replies({"hitCount": 1, "citationList": {
            "citation": [{"id": "4321", "source": "MED", "title": "Citing article", "pubYear": "2025"}]
        }}, xml)
        citation = literature.open_literature("citations", "med:1234", public=True)
        [record] = citation["results"]
        self.assertEqual(record["evidence_tier"], "metadata")
        self.assertEqual(record["landing_url"], "https://europepmc.org/article/MED/4321")
        full_text = literature.open_literature("full-text", "pmc1234", public=True, limit=2)
        [record] = full_text["results"]
        self.assertEqual(record["evidence_tier"], "full_text_sections")
        self.assertEqual((record["title"], record["year"]), ("Synthetic study", 2024))
        self.assertEqual(record["landing_url"], "https://europepmc.org/articles/PMC1234")
        method, nested = record["sections"]
        self.assertEqual((method["id"], method["text"]), ("m1", "Design details."))
        self.assertEqual(nested["heading"], "Sampling")
        self.assertEqual(full_text["sources"][0]["matched_count"], 3)
        self.assertTrue(full_text["sources"][0]["truncated"])
        self.assertEqual([urlsplit(req[2]).path for req in network.requests],
                         ["/europepmc/webservices/rest/MED/1234/citations",
                          "/europepmc/webservices/rest/PMC1234/fullTextXML"])
        self.assertEqual(len(network.requests), 2)

    def test_full_text_denial_and_unsafe_xml_are_visible(self):
        for reply, error in [
            ((404, b"", {}), "http_404"),
            (b"<!DOCTYPE article [<!ENTITY internal 'fixture'>]><article/>", "unsafe_xml"),
            (b"<article><front/></article>", "full_text_body_unavailable"),
            (b"<article><body></article>", "malformed_response"),
        ]:
            with self.subTest(error=error):
                self.replies(reply)
                result = literature.open_literature("full-text", "PMC1234", public=True)
                self.assertEqual(result["sources"][0]["error"], error)
                self.assertEqual(result["status"], "error")

    def test_no_redirects_external_input_credentials_or_paid_fallback(self):
        with patch.dict("os.environ", {"HTTPS_PROXY": "https://example.invalid",
                                       "CROSSREF_API_KEY": "synthetic-test-value"}):
            network = self.replies((302, b"", {"Location": "https://example.invalid"}))
            report = literature.open_literature("search", "fixture", public=True, provider="crossref")
        self.assertEqual(report["sources"][0]["error"], "http_302")
        self.assertEqual(len(network.requests), 1)
        self.assertEqual(network.requests[0][0], "api.crossref.org")
        self.assertNotIn("Authorization", network.requests[0][3])

        self.network.reset_mock()
        for action, query in [("doi", "https://example.invalid/10.1234/fixture"),
                              ("doi", "https://doi.org/10.1234/%2e%2e/%2e%2e/other"),
                              ("citations", "MED:../../search"),
                              ("full-text", "PMC1234?format=xml")]:
            with self.subTest(action=action), self.assertRaises(ValueError):
                literature.open_literature(action, query, public=True)
        with self.assertRaisesRegex(ValueError, "opt-in"):
            literature.open_literature("search", "fixture")
        with self.assertRaisesRegex(ValueError, "provider"):
            literature.open_literature("search", "fixture", public=True, provider="other")
        with self.assertRaisesRegex(ValueError, "limit"):
            literature.open_literature("search", "fixture", public=True, limit=26)
        self.network.assert_not_called()

    def test_response_byte_cap_and_incomplete_http_body(self):
        with patch.object(literature, "_MAX_RESPONSE", 8):
            self.replies(b"x" * 9, (200, b"{}", {"Content-Length": "8"}))
            report = literature.open_literature("search", "fixture", public=True)
        self.assertEqual([source["error"] for source in report["sources"]],
                         ["response_too_large", "incomplete_response"])

    def test_caller_deadline_covers_stalled_connect(self):
        release = Event()
        closed = Event()

        class Connection:
            sock = None

            def connect(self):
                release.wait(2)

            def close(self):
                closed.set()

        self.network.side_effect = None
        self.network.return_value = Connection()
        try:
            with patch.object(literature, "_TIMEOUT", 0.05):
                report = literature.open_literature("search", "fixture", public=True, provider="crossref")
            self.assertEqual(report["sources"][0]["error"], "timeout")
        finally:
            release.set()
        self.assertTrue(closed.wait(1))

    def test_library_uses_only_the_verified_export_and_search_stays_independent(self):
        with TemporaryDirectory() as root, patch.dict("os.environ", {
            "ODYSSEUS_ZOTERO_SNAPSHOT_DIR": root, "ODYSSEUS_ZOTERO_SNAPSHOT_MAX_AGE_HOURS": "48",
        }):
            created = datetime.now(timezone.utc) - timedelta(minutes=1)
            directory = Path(root) / (created.strftime("%Y%m%dT%H%M%S%fZ-") + "0" * 32)
            directory.mkdir()
            bib = b"fixture"
            database = b"opaque fixture database"
            items = json.dumps([{"library_id": 1, "key": "FIXTURE1", "fields": {
                "title": "Local synthetic study", "date": "2024-06-01",
                "DOI": "10.1234/local", "url": "https://example.invalid/library",
            }}]).encode()
            manifest = {"created_at": created.isoformat(), "sha256": sha256(database).hexdigest(),
                        "exports_sha256": {"library.json": sha256(items).hexdigest(),
                                           "library.bib": sha256(bib).hexdigest()}}
            (directory / "manifest.json").write_text(json.dumps(manifest))
            (directory / "zotero.sqlite").write_bytes(database)
            (directory / "library.json").write_bytes(items)
            (directory / "library.bib").write_bytes(bib)

            local = literature.open_literature("library", "synthetic study")
            self.network.assert_not_called()
            self.assertIsNone(local["public_query"])
            self.assertEqual(local["results"][0]["title"], "Local synthetic study")
            self.assertEqual(local["sources"][0]["snapshot"]["sha256"], manifest["sha256"])
            self.assertEqual(literature.open_literature("library", "absent")["status"], "no_matches")
            (directory / "library.json").write_bytes(b"tampered")
            unavailable = literature.open_literature("library", "synthetic")
            self.assertEqual(unavailable["sources"][0]["error"], "zotero_snapshot_invalid")
            self.network.assert_not_called()

            network = self.replies(crossref([]), europe_pmc([]))
            with patch("src.zotero_snapshot.current_snapshot", side_effect=AssertionError):
                report = literature.open_literature("search", "public fixture", public=True)
            self.assertEqual(report["status"], "no_matches")
            self.assertTrue(all("local" not in request[2] for request in network.requests))


class CliTests(unittest.TestCase):
    def run_cli(self, *args):
        script = Path(__file__).resolve().parents[1] / "scripts" / "open_literature.py"
        with TemporaryDirectory() as cwd:
            env = {**os.environ, "ODYSSEUS_ZOTERO_SNAPSHOT_DIR": cwd}
            return subprocess.run([sys.executable, "-I", "-S", str(script), *args], cwd=cwd,
                                  env=env, capture_output=True, text=True, timeout=3)

    def test_guide_runs_from_other_directory_without_site_packages(self):
        process = self.run_cli("guide")
        self.assertEqual(process.returncode, 0, process.stderr)
        self.assertEqual(json.loads(process.stdout), literature.open_literature("guide"))

    def test_online_cli_requires_public_opt_in(self):
        process = self.run_cli("search", "synthetic query")
        self.assertEqual(process.returncode, 2, process.stderr)
        self.assertIn("opt-in", json.loads(process.stdout)["error"])

    def test_library_cli_reports_a_missing_snapshot(self):
        process = self.run_cli("library", "synthetic query")
        self.assertEqual(process.returncode, 1, process.stderr)
        report = json.loads(process.stdout)
        self.assertIsNone(report["public_query"])
        self.assertEqual(report["sources"][0]["error"], "zotero_snapshot_missing")
