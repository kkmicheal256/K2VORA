import tempfile
import unittest
from pathlib import Path
from k2vora.graphics import GraphicsSettings, GraphicsSettingsStore, SCENES, TRANSITIONS, LAYOUTS, compose_camera_transition

class BuiltInGraphicsTests(unittest.TestCase):
    def test_many_built_in_animated_scenes(self):
        self.assertGreaterEqual(len(SCENES), 10)
        for name in ("Aurora","Neon club","Festival lasers","Electric spectrum","Cosmic nebula","Golden celebration"):
            self.assertIn(name, SCENES)

    def test_no_external_background_file_required(self):
        settings=GraphicsSettings()
        self.assertEqual(settings.scene,"Aurora")
        self.assertFalse(hasattr(settings,"background_path"))

    def test_editable_template_settings_round_trip(self):
        with tempfile.TemporaryDirectory() as directory:
            store=GraphicsSettingsStore(Path(directory)/"graphics.json")
            value=GraphicsSettings(scene="Neon club",layout="Event stage",title="Youth Night",subtitle="FRIDAY 7 PM",
                                   font_size=58,accent_color="#ff33dd",transition="Wipe left")
            store.save(value)
            loaded=store.load()
            self.assertEqual(loaded.scene,"Neon club")
            self.assertEqual(loaded.title,"Youth Night")
            self.assertEqual(loaded.subtitle,"FRIDAY 7 PM")
            self.assertEqual(loaded.transition,"Wipe left")
            self.assertEqual(loaded.accent_color,"#ff33dd")

    def test_camera_transition_composer_handles_empty_old_frame(self):
        from PySide6.QtGui import QImage, QColor
        from PySide6.QtCore import Qt
        new = QImage(64, 36, QImage.Format.Format_ARGB32)
        new.fill(QColor("#ff0000"))
        result = compose_camera_transition(None, new, "Fade", 0.5)
        self.assertEqual(result.size(), new.size())
        self.assertEqual(result.pixelColor(20, 20).red(), 255)

    def test_camera_wipe_transition_reveals_new_frame_progressively(self):
        from PySide6.QtGui import QImage, QColor
        old = QImage(100, 50, QImage.Format.Format_ARGB32)
        old.fill(QColor("#0000ff"))
        new = QImage(100, 50, QImage.Format.Format_ARGB32)
        new.fill(QColor("#ff0000"))
        result = compose_camera_transition(old, new, "Wipe left", 0.5)
        self.assertGreater(result.pixelColor(10, 20).red(), result.pixelColor(90, 20).red())
        self.assertEqual(compose_camera_transition(old, new, "Instant", 0.0).pixelColor(90,20).red(),255)

    def test_transition_catalog(self):
        self.assertIn("Fade",TRANSITIONS)
        self.assertIn("Wipe left",TRANSITIONS)
        self.assertIn("Soft reveal",TRANSITIONS)

if __name__=="__main__":
    unittest.main()
