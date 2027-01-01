import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

from backup_sqlite import backup


class RecoveryTests(unittest.TestCase):
    def test_backup_restore(self):
        with tempfile.TemporaryDirectory() as folder:
            source, snapshot, restored = (
                Path(folder) / name for name in ("source.db", "snapshot.db", "restored.db")
            )
            with closing(sqlite3.connect(source)) as db:
                db.execute("CREATE TABLE entry (id INTEGER)")
                db.execute("INSERT INTO entry VALUES (1)")
                db.commit()
                backup(source, snapshot)
                db.execute("DELETE FROM entry")
                db.commit()
            with self.assertRaises(FileExistsError):
                backup(snapshot, source)
            backup(snapshot, restored)
            with closing(sqlite3.connect(restored)) as db:
                self.assertEqual(db.execute("SELECT id FROM entry").fetchall(), [(1,)])
