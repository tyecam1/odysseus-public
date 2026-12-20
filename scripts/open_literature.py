#!/usr/bin/env python3
"""Search local Zotero metadata and explicitly public scholarly APIs. Outputs JSON."""

import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.open_literature import DEFAULT_LIMIT, MAX_RESULTS, open_literature


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest="action", required=True)
    actions.add_parser("guide", help="show the evidence playbook and data model")
    commands = (
        ("library", "search a verified local Zotero metadata snapshot", "query"),
        ("search", "search bibliographic records", "query"),
        ("doi", "retrieve Crossref metadata and deposited references", "doi"),
        ("citations", "find citing records in Europe PMC", "source:id"),
        ("full-text", "retrieve open Europe PMC article sections", "pmcid"),
    )
    for name, help_text, value_name in commands:
        command = actions.add_parser(name, help=help_text)
        command.add_argument("query", metavar=value_name)
        command.add_argument("--limit", type=int, default=DEFAULT_LIMIT,
                             help=f"maximum items per source (1–{MAX_RESULTS}, default {DEFAULT_LIMIT})")
        if name != "library":
            command.add_argument("--public", action="store_true",
                                 help="confirm the query or identifier can be sent to the public API")
        if name == "search":
            command.add_argument("--provider", choices=("both", "crossref", "europe_pmc"), default="both")
    args = vars(parser.parse_args())
    try:
        result = open_literature(**args)
    except ValueError as exc:
        print(json.dumps({"status": "error", "error": str(exc)}))
        return 2
    print(json.dumps(result, indent=2))
    return 1 if result.get("status") == "error" else 0


if __name__ == "__main__":
    sys.exit(main())
