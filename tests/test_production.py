import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from k2vora.production import MediaAssetLibrary, FFmpegStreamOutput

class ProductionInputTests(unittest.TestCase):
    def test_imports_user_graphics_into_managed_folder(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            source=root/"stage.png"
            source.write_bytes(b"fake-image")
            library=MediaAssetLibrary(root/"media")
            imported=library.import_file(source)
            self.assertTrue(imported.exists())
            self.assertEqual(imported.read_bytes(),b"fake-image")
            self.assertEqual(library.list_assets(),[imported])

    def test_rejects_unsupported_media(self):
        with tempfile.TemporaryDirectory() as directory:
            source=Path(directory)/"bad.exe"
            source.write_text("x")
            with self.assertRaises(ValueError):
                MediaAssetLibrary(Path(directory)/"media").import_file(source)

    def test_stream_requires_rtmp_url(self):
        stream=FFmpegStreamOutput()
        with self.assertRaises(ValueError):
            stream.start("https://example.com/live",1280,720)

if __name__=="__main__":
    unittest.main()
