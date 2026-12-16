import os
import tempfile
import unittest
from k2vora.__main__ import main


class DesktopSmokeTests(unittest.TestCase):
    def test_full_desktop_ui_starts_without_user_interaction(self):
        keys = ["K2VORA_DATA_DIR", "K2VORA_SMOKE_TEST", "QT_QPA_PLATFORM",
                "QTWEBENGINE_DISABLE_SANDBOX"]
        previous = {key: os.environ.get(key) for key in keys}
        try:
            with tempfile.TemporaryDirectory() as folder:
                os.environ["K2VORA_DATA_DIR"] = folder
                os.environ["K2VORA_SMOKE_TEST"] = "1"
                os.environ["QT_QPA_PLATFORM"] = "offscreen"
                os.environ["QTWEBENGINE_DISABLE_SANDBOX"] = "1"
                self.assertEqual(main(), 0)
        finally:
            for key, value in previous.items():
                if value is None:
                    os.environ.pop(key, None)
                else:
                    os.environ[key] = value


if __name__ == "__main__":
    unittest.main()
