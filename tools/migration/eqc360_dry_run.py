#!/usr/bin/env python3
"""Read-only audit/dry-run planner for ELECTRICAL QC 360 JSON exports.

This tool never connects to Firebase or Cloudflare and never writes to the source.
It emits a compact JSON report; it deliberately does not export record payloads or
embedded photos. Run a separate reviewed exporter for an isolated D1 staging import.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any


def canonical_bytes(value: Any) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"), default=str).encode("utf-8")


def digest(value: Any) -> str:
    return hashlib.sha256(canonical_bytes(value)).hexdigest()


def walk(value: Any):
    if isinstance(value, dict):
        for key, child in value.items():
            yield str(key), child
            yield from walk(child)
    elif isinstance(value, list):
        for child in value:
            yield "", child
            yield from walk(child)


def photo_audit(store: dict[str, Any]) -> dict[str, int]:
    data_uris = 0
    data_uri_chars = 0
    url_refs = 0
    local_refs = 0
    for _, value in walk(store):
        if isinstance(value, str):
            low = value.lower()
            if low.startswith("data:image/") and ";base64," in low:
                data_uris += 1
                data_uri_chars += len(value)
            elif low.startswith(("https://", "http://")) and any(
                token in low for token in ("image", "photo", "upload", "storage", ".jpg", ".jpeg", ".png", ".webp")
            ):
                url_refs += 1
            elif low.startswith(("blob:", "file:")):
                local_refs += 1
    return {
        "embedded_image_data_uris": data_uris,
        "embedded_image_data_uri_characters": data_uri_chars,
        "possible_remote_photo_urls": url_refs,
        "local_blob_or_file_references": local_refs,
    }


def build_report(source: Path) -> dict[str, Any]:
    raw = source.read_bytes()
    document = json.loads(raw)
    if not isinstance(document, dict) or not isinstance(document.get("store"), dict):
        raise ValueError("Expected an export object containing a store object")

    store = document["store"]
    collections: dict[str, Any] = {}
    planned_rows = 0
    synthetic_ids = 0
    duplicate_ids = 0

    for name, value in store.items():
        if isinstance(value, list):
            seen: set[str] = set()
            missing_id_count = 0
            duplicate_count = 0
            row_hashes = []
            for position, item in enumerate(value):
                existing = item.get("id") if isinstance(item, dict) else None
                content_hash = digest(item)
                if existing is not None and str(existing).strip():
                    record_id = str(existing)
                else:
                    missing_id_count += 1
                    synthetic_ids += 1
                    record_id = f"dryrun:{name}:{position:06d}:{content_hash[:16]}"
                if record_id in seen:
                    duplicate_count += 1
                seen.add(record_id)
                row_hashes.append(content_hash)
            planned_rows += len(value)
            duplicate_ids += duplicate_count
            collections[name] = {
                "kind": "record_collection",
                "source_count": len(value),
                "planned_rows": len(value),
                "missing_id_count": missing_id_count,
                "duplicate_id_count": duplicate_count,
                "content_hashes_sha256": row_hashes,
            }
        else:
            collections[name] = {
                "kind": "app_state",
                "source_key_count": len(value) if isinstance(value, (dict, str, list)) else 1,
                "payload_sha256": digest(value),
            }

    return {
        "tool": "eqc360-read-only-dry-run",
        "source_file": source.name,
        "source_bytes": len(raw),
        "source_sha256": hashlib.sha256(raw).hexdigest(),
        "json_valid": True,
        "app": document.get("app"),
        "exported_at": document.get("exportedAt"),
        "collections": collections,
        "summary": {
            "store_keys": len(store),
            "planned_record_rows": planned_rows,
            "synthetic_ids_required": synthetic_ids,
            "duplicate_ids_detected": duplicate_ids,
            "photos": photo_audit(store),
        },
        "safety": {
            "source_modified": False,
            "firebase_contacted": False,
            "cloudflare_contacted": False,
            "data_imported": False,
            "payloads_or_photos_written_to_report": False,
        },
        "next_gate": "Review ID collisions and photo classification before building any staging importer.",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("backup", type=Path, help="Path to the original JSON export")
    parser.add_argument("--report", type=Path, help="Optional report output path; defaults to stdout")
    args = parser.parse_args()
    report = build_report(args.backup)
    rendered = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    if args.report:
        args.report.write_text(rendered, encoding="utf-8")
    else:
        print(rendered, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
