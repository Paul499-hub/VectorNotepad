r"""Run with .\run_test.ps1 test_note_crud -Mode gpu"""

import os
import unittest
from urllib.error import HTTPError
from uuid import uuid4

from qdrant_client import QdrantClient, models

from tests.reusable import create_test_note_chunks, request


class NoteCrudTest(unittest.TestCase):
    def setUp(self):
        self.client = QdrantClient(host=os.environ["QDRANT_HOST"], port=int(os.environ["QDRANT_PORT"]))
        self.addCleanup(self.client.close)

    def chunk_count(self, note_id):
        # A stale point can be hidden by the search API once its SQLite row is gone.
        return self.client.count(
            collection_name=os.environ.get("QDRANT_COLLECTION_NAME", "notes"),
            count_filter=models.Filter(must=[
                models.FieldCondition(key="sqlite_note_id", match=models.MatchValue(value=note_id))
            ]),
            exact=True,
        ).count

    def assert_search_matches(self, marker, expected):
        for path in ("/sqlite/get", "/sqlite/search_fts_bm25"):
            with self.subTest(path=path, marker=marker):
                results = request("POST", path, {"text": marker})
                self.assertEqual([(n["id"], n["text"]) for n in results], expected)

    def test_create_and_read_note(self):
        marker = uuid4().hex
        text = f"# Užrašas\n\nPirkinių sąrašas – pienas ir duona.\n{marker}"
        saved = create_test_note_chunks(self, text)
        note_id = saved["id"]
        self.assertGreater(note_id, 0)
        self.assertEqual(saved["text"], text)

        note = request("GET", f"/sqlite/get_note/{note_id}")
        self.assertEqual(note["id"], note_id)
        self.assertEqual(note["text"], text)
        self.assertIn("<h1>Užrašas</h1>", note["html_md"])
        self.assert_search_matches(marker, [(note_id, text)])
        self.assertGreater(self.chunk_count(note_id), 0)

    def test_edit_replaces_text_and_old_chunks(self):
        old_marker, new_marker = uuid4().hex, uuid4().hex
        limit = request("GET", "/embed/vector_chunk_config")["chunk_limit"]
        original = "meeting notes " * limit + old_marker
        replacement = f"Updated schedule {new_marker}"
        note_id = create_test_note_chunks(self, original)["id"]
        self.assertGreater(self.chunk_count(note_id), 1)
        self.assert_search_matches(old_marker, [(note_id, original)])

        updated = request("PATCH", "/storage/update_note_chunks", {"id": note_id, "text": replacement})
        self.assertEqual(int(updated["updated_id"]), note_id)
        self.assertEqual(updated["old_text"], original)
        self.assertEqual(updated["new_text"], replacement)
        note = request("GET", f"/sqlite/get_note/{note_id}")
        self.assertEqual(note["text"], replacement)
        self.assert_search_matches(old_marker, [])
        self.assert_search_matches(new_marker, [(note_id, replacement)])
        self.assertEqual(self.chunk_count(note_id), 1)

    def test_delete_removes_note_and_rejects_later_operations(self):
        marker = uuid4().hex
        # Delete explicitly here so the shared cleanup doesn't try to delete twice.
        saved = request("POST", "/storage/save_note_chunks", {"text": f"Reminder {marker}"})
        note_id = saved["id"]
        deleted = request("DELETE", f"/storage/del/{note_id}")
        self.assertEqual(deleted["deleted_note_id"], note_id)
        self.assert_search_matches(marker, [])
        self.assertEqual(self.chunk_count(note_id), 0)

        for method, path, payload in (
            ("GET", f"/sqlite/get_note/{note_id}", None),
            ("PATCH", "/storage/update_note_chunks", {"id": note_id, "text": "Already deleted"}),
            ("DELETE", f"/storage/del/{note_id}", None),
        ):
            with self.subTest(method=method):
                with self.assertRaises(HTTPError) as error:
                    request(method, path, payload)
                self.assertEqual(error.exception.code, 400)
                self.assertIn("not found", str(error.exception))

    def test_update_without_text_keeps_original_note(self):
        text = f"Keep this note {uuid4().hex}"
        note_id = create_test_note_chunks(self, text)["id"]
        with self.assertRaises(HTTPError) as error:
            request("PATCH", "/storage/update_note_chunks", {"id": note_id})
        self.assertEqual(error.exception.code, 422)
        note = request("GET", f"/sqlite/get_note/{note_id}")
        self.assertEqual(note["text"], text)


if __name__ == "__main__":
    unittest.main()
