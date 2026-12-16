import tempfile
import unittest
from pathlib import Path

from k2vora.ministry import ChurchProfile
from k2vora.public_portal import (PortalSettings, generate_public_portal, validate_public_url,
                                  publish_audience_update)


class PublicPortalTests(unittest.TestCase):
    def profile(self):
        return ChurchProfile(church_name="Grace & Hope <Ministry>",
                             description="A community church",
                             phone="+256 700 123456",
                             email="hello@example.org",
                             country="Uganda")

    def test_requires_https_urls(self):
        with self.assertRaises(ValueError):
            validate_public_url("http://example.org")
        with self.assertRaises(ValueError):
            validate_public_url("javascript:alert(1)")

    def test_generates_portal_and_two_qrs(self):
        with tempfile.TemporaryDirectory() as folder:
            result = generate_public_portal(
                self.profile(),
                PortalSettings("https://church.example.org", "https://download.example.org"),
                folder,
            )
            for path in result.values():
                self.assertTrue(Path(path).is_file(), path)
            html = Path(result["portal_html"]).read_text(encoding="utf-8")
            self.assertIn("Grace &amp; Hope &lt;Ministry&gt;", html)
            self.assertIn("tel:+256 700 123456", html)
            self.assertTrue(Path(result["portal_qr"]).read_bytes().startswith(b"\x89PNG"))
            self.assertTrue(Path(result["download_qr"]).read_bytes().startswith(b"\x89PNG"))

    def test_viewer_is_generated_and_uses_safe_text_rendering(self):
        with tempfile.TemporaryDirectory() as folder:
            result = generate_public_portal(
                self.profile(),
                PortalSettings("https://church.example.org", "https://download.example.org"),
                folder,
            )
            viewer = Path(result["viewer_html"]).read_text(encoding="utf-8")
            self.assertIn('fetch("audience-live.json?ts="+Date.now()', viewer)
            self.assertIn("message.textContent=translated || liveData.original_text", viewer)
            self.assertNotIn("innerHTML", viewer)
            self.assertIn('id="audience-language"', viewer)
            self.assertIn('id="speak-message"', viewer)
            self.assertIn("window.speechSynthesis.speak(utterance)", viewer)
            self.assertIn("renderMessage()", viewer)
            self.assertIn('"viewer.html"', Path(result["manifest"]).read_text(encoding="utf-8"))

    def test_publishes_manual_audience_message_and_suppresses_translation(self):
        with tempfile.TemporaryDirectory() as folder:
            path = publish_audience_update(folder, "Welcome to worship", "lg", "single_language",
                                           {"en": "Welcome"})
            import json
            payload = json.loads(Path(path).read_text(encoding="utf-8"))
            self.assertEqual(payload["original_text"], "Welcome to worship")
            self.assertEqual(payload["source_language"], "lg")
            self.assertEqual(payload["translations"], {})
            self.assertIn("updated_at", payload)

    def test_rejects_unknown_audience_mode(self):
        with tempfile.TemporaryDirectory() as folder:
            with self.assertRaises(ValueError):
                publish_audience_update(folder, "Hello", "en", "unknown")

    def test_requires_ministry_name(self):
        with tempfile.TemporaryDirectory() as folder:
            with self.assertRaises(ValueError):
                generate_public_portal(ChurchProfile(), PortalSettings(
                    "https://church.example.org", "https://download.example.org"), folder)


if __name__ == "__main__":
    unittest.main()
