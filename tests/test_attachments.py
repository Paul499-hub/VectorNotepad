r"""Run with .\run_test.ps1 test_attachments -Mode gpu"""

import unittest
from urllib.parse import quote

import httpx

from tests.reusable import TEST_API_URL, create_test_note_chunks, request


class AttachmentTest(unittest.TestCase):
    def setUp(self):
        # Uploads use multipart form data and downloads return raw bytes.
        self.client = httpx.Client(base_url=TEST_API_URL, timeout=30, trust_env=False)
        self.addCleanup(self.client.close)
        self.note_id = create_test_note_chunks(self, "Meeting notes")["id"]

    def upload(self, note_id, files):
        response = self.client.post(
            "/storage/store_files",
            data={"note_id": str(note_id)},
            files=[("files", file) for file in files],
        )
        self.assertEqual(response.status_code, 200, response.text)
        return response.json()["files"]

    def metadata(self, note_id):
        return request("GET", f"/sqlite/get_note_attachment_metadata/{note_id}")

    def assert_download(self, file_id, filename, data):
        response = self.client.get(f"/sqlite/get_file/{file_id}")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.content, data)
        self.assertEqual(response.headers["content-type"], "application/octet-stream")
        self.assertEqual(response.headers["x-content-type-options"], "nosniff")
        self.assertEqual(
            response.headers["content-disposition"],
            f"attachment; filename*=UTF-8''{quote(filename, safe='')}",
        )

    def test_multiple_files_metadata_and_downloads(self):
        self.assertEqual(self.metadata(self.note_id), [])
        files = [
            ("Užrašų sąrašas.txt", "Pirmas įrašas\nAntras įrašas".encode("utf-8"), "text/plain"),
            ("sample.bin", bytes(range(256)), "application/octet-stream"),
            ("empty.txt", b"", "text/plain"),
        ]
        uploaded = self.upload(self.note_id, files)
        self.assertEqual(len(uploaded), len(files))
        self.assertEqual(len({item["id"] for item in uploaded}), len(files))
        ids = {item["filename"]: item["id"] for item in uploaded}
        expected = []
        for filename, data, content_type in files:
            file_id = ids[filename]
            expected.append({
                "id": file_id, "filename": filename,
                "content_type": content_type, "size_bytes": len(data),
            })
            self.assert_download(file_id, filename, data)
        self.assertCountEqual(uploaded, [dict(item, note_id=self.note_id) for item in expected])
        self.assertCountEqual(self.metadata(self.note_id), expected)

    def test_edit_preserves_attachment(self):
        file = ("agenda.txt", b"Monday meeting", "text/plain")
        uploaded = self.upload(self.note_id, [file])
        before = self.metadata(self.note_id)
        self.assertEqual(len(before), 1)

        request("PATCH", "/storage/update_note_chunks", {"id": self.note_id, "text": "Updated notes"})
        self.assertEqual(self.metadata(self.note_id), before)
        self.assert_download(uploaded[0]["id"], file[0], file[1])

    def test_delete_only_removes_attachments_from_deleted_note(self):
        name = "agenda.txt"
        kept = self.upload(self.note_id, [(name, b"Keep me", "text/plain")])[0]
        # Delete this second note explicitly, even if its upload fails.
        other_id = request("POST", "/storage/save_note_chunks", {"text": "Other meeting"})["id"]
        try:
            removed = self.upload(other_id, [(name, b"Delete me", "text/plain")])[0]
            self.assertEqual([item["id"] for item in self.metadata(self.note_id)], [kept["id"]])
            self.assertEqual([item["id"] for item in self.metadata(other_id)], [removed["id"]])
            self.assert_download(removed["id"], name, b"Delete me")
        finally:
            request("DELETE", f"/storage/del/{other_id}")

        self.assertEqual(self.metadata(other_id), [])
        response = self.client.get(f"/sqlite/get_file/{removed['id']}")
        self.assertEqual(response.status_code, 404)
        self.assertEqual([item["id"] for item in self.metadata(self.note_id)], [kept["id"]])
        self.assert_download(kept["id"], name, b"Keep me")

    def test_missing_files_rejected(self):
        response = self.client.post("/storage/store_files", data={"note_id": str(self.note_id)})
        self.assertEqual(response.status_code, 422)
        self.assertEqual(self.metadata(self.note_id), [])


if __name__ == "__main__":
    unittest.main()
