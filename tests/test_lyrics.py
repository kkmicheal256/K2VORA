import tempfile
import unittest
from pathlib import Path

from k2vora.lyrics import LyricsLibrary


class LyricsLibraryTests(unittest.TestCase):
    def test_save_update_load_and_delete_song(self):
        with tempfile.TemporaryDirectory() as folder:
            library = LyricsLibrary(Path(folder) / "lyrics.sqlite")
            song_id = library.save("Amazing Grace", "First verse")
            self.assertEqual(library.get(song_id), ("Amazing Grace", "First verse"))
            self.assertEqual(library.save("amazing grace", "Updated verse"), song_id)
            self.assertEqual(library.get(song_id), ("Amazing Grace", "Updated verse"))
            self.assertTrue(library.delete(song_id))
            self.assertIsNone(library.get(song_id))

    def test_requires_title_and_lyrics(self):
        with tempfile.TemporaryDirectory() as folder:
            library = LyricsLibrary(Path(folder) / "lyrics.sqlite")
            with self.assertRaisesRegex(ValueError, "title"):
                library.save("", "Words")
            with self.assertRaisesRegex(ValueError, "lyrics"):
                library.save("Song", "")


if __name__ == "__main__":
    unittest.main()
