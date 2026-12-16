import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile
from k2vora.backup import create_backup


class BackupTests(unittest.TestCase):
    def test_creates_archive_with_ministry_data(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder) / "K2VORA"
            root.mkdir()
            (root / "church-profile.json").write_text('{"church_name":"Sample"}', encoding="utf-8")
            (root / "studio.db").write_bytes(b"database")
            target = Path(folder) / "export" / "backup.zip"
            create_backup(root, target)
            with ZipFile(target) as archive:
                self.assertIn("church-profile.json", archive.namelist())
                self.assertIn("studio.db", archive.namelist())


if __name__ == "__main__":
    unittest.main()
