import json
import tempfile
import unittest
from pathlib import Path

from eqc360_dry_run import build_report


class DryRunClassificationTests(unittest.TestCase):
    def make_backup(self, store):
        handle = tempfile.NamedTemporaryFile(mode="w", suffix=".json", encoding="utf-8", delete=False)
        json.dump({"app": "ELECTRICAL QC 360", "exportedAt": "test", "store": store}, handle)
        handle.close()
        self.addCleanup(Path(handle.name).unlink, missing_ok=True)
        return Path(handle.name)

    def test_state_array_is_not_imported_as_records(self):
        source = self.make_backup({
            "areas": [{"id": "area-1", "name": "A"}],
            "selectedChecklistBoard": ["board-a", "board-b"],
            "checkstate": {"criterion-1": False},
        })
        report = build_report(source)
        self.assertEqual(report["collections"]["areas"]["kind"], "record_collection")
        self.assertEqual(report["collections"]["selectedChecklistBoard"]["kind"], "app_state")
        self.assertEqual(report["collections"]["selectedChecklistBoard"]["shape"], "state_array")
        self.assertEqual(report["summary"]["planned_record_rows"], 1)

    def test_missing_ids_are_deterministic_and_not_written_to_source(self):
        store = {"projects": [{"name": "Project A"}, {"name": "Project B"}]}
        source = self.make_backup(store)
        original = source.read_bytes()
        first = build_report(source)
        second = build_report(source)
        self.assertEqual(first["collections"]["projects"]["content_hashes_sha256"],
                         second["collections"]["projects"]["content_hashes_sha256"])
        self.assertEqual(first["summary"]["synthetic_ids_required"], 2)
        self.assertEqual(source.read_bytes(), original)

    def test_empty_collections_are_preserved(self):
        source = self.make_backup({"tests": [], "areas": []})
        report = build_report(source)
        self.assertEqual(report["collections"]["tests"]["source_count"], 0)
        self.assertEqual(report["collections"]["areas"]["source_count"], 0)

    def test_duplicate_ids_are_reported_not_removed(self):
        source = self.make_backup({"areas": [{"id": "same"}, {"id": "same"}]})
        report = build_report(source)
        self.assertEqual(report["collections"]["areas"]["source_count"], 2)
        self.assertEqual(report["summary"]["duplicate_ids_detected"], 1)


if __name__ == "__main__":
    unittest.main()
