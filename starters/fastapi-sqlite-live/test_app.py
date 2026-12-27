"""Zero-dependency smoke test verifying SQLite WAL mode and CRUD persistence."""
from __future__ import annotations

import os
import tempfile
import unittest

tmp_db = tempfile.NamedTemporaryFile(suffix=".sqlite3", delete=False)
tmp_db.close()
os.environ["SQLITE_DB_PATH"] = tmp_db.name

import main  # noqa: E402


class FastAPISQLiteStarterTest(unittest.TestCase):
    @classmethod
    def tearDownClass(cls) -> None:
        for suffix in ("", "-wal", "-shm"):
            p = tmp_db.name + suffix
            if os.path.exists(p):
                os.unlink(p)

    def test_wal_and_crud(self) -> None:
        h = main.health()
        self.assertTrue(h["ok"])
        self.assertEqual(h["sqlite_journal_mode"].lower(), "wal")

        created = main.create_item(main.ItemCreate(title="Ship live URL in 1s"))
        self.assertEqual(created["title"], "Ship live URL in 1s")

        listed = main.list_items()
        self.assertEqual(len(listed["items"]), 1)
        self.assertEqual(listed["items"][0]["id"], created["id"])

        main.delete_item(created["id"])
        self.assertEqual(len(main.list_items()["items"]), 0)


if __name__ == "__main__":
    unittest.main()
