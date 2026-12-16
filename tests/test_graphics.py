import tempfile
import unittest
from pathlib import Path
from k2vora.graphics import GraphicsSettings, GraphicsSettingsStore, THEMES

class GraphicsSettingsTests(unittest.TestCase):
    def test_theme_catalog_includes_animated_styles(self):
        self.assertIn("Animated blue", THEMES)
        self.assertIn("Animated purple", THEMES)

    def test_settings_round_trip(self):
        with tempfile.TemporaryDirectory() as directory:
            store = GraphicsSettingsStore(Path(directory) / "graphics.json")
            store.save(GraphicsSettings(text="Sunday service", font_size=54,
                                        theme="Royal purple", bold=False))
            loaded = store.load()
            self.assertEqual(loaded.text, "Sunday service")
            self.assertEqual(loaded.font_size, 54)
            self.assertEqual(loaded.theme, "Royal purple")
            self.assertFalse(loaded.bold)

    def test_corrupt_settings_fall_back_to_defaults(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "graphics.json"
            path.write_text("{broken", encoding="utf-8")
            self.assertEqual(GraphicsSettingsStore(path).load().theme, "Midnight blue")

if __name__ == "__main__":
    unittest.main()
