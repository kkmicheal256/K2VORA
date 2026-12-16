import tempfile, unittest
from pathlib import Path
from k2vora.ministry import (ChurchProfile, ChurchProfileStore, AudienceLanguageMode,
                             audience_payload, AudienceSettings, AudienceSettingsStore)

class MinistryTests(unittest.TestCase):
    def test_profile_is_customer_configurable_and_persistent(self):
        with tempfile.TemporaryDirectory() as folder:
            store=ChurchProfileStore(Path(folder)/"profile.json")
            profile=ChurchProfile(church_name="Example Ministry",country="Uganda")
            store.save(profile)
            self.assertEqual(store.load().church_name,"Example Ministry")
            self.assertEqual(store.load().country,"Uganda")
    def test_profile_requires_name(self):
        with tempfile.TemporaryDirectory() as folder:
            with self.assertRaises(ValueError):
                ChurchProfileStore(Path(folder)/"profile.json").save(ChurchProfile())
    def test_single_language_suppresses_translation(self):
        result=audience_payload("Good morning","en",AudienceLanguageMode.NO_TRANSLATION,{"lg":"Wasuze otya"})
        self.assertEqual(result["translations"],{})
        self.assertEqual(result["original_text"],"Good morning")
    def test_multilingual_mode_keeps_selected_translations(self):
        result=audience_payload("Good morning","en",AudienceLanguageMode.MULTILINGUAL,{"lg":"Wasuze otya"})
        self.assertEqual(result["translations"],{"lg":"Wasuze otya"})


    def test_audience_language_settings_persist_across_restarts(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "audience-settings.json"
            store = AudienceSettingsStore(path)
            store.save(AudienceSettings(
                mode=AudienceLanguageMode.MULTILINGUAL.value,
                source_language="lg"
            ))
            restored = AudienceSettingsStore(path).load()
            self.assertEqual(restored.mode, AudienceLanguageMode.MULTILINGUAL.value)
            self.assertEqual(restored.source_language, "lg")

    def test_audience_settings_loads_defaults_from_partial_file(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "settings.json"
            path.write_text("{}", encoding="utf-8")
            restored = AudienceSettingsStore(path).load()
            self.assertEqual(restored.mode, AudienceLanguageMode.NO_TRANSLATION.value)
            self.assertEqual(restored.source_language, "auto")

    def test_audience_settings_reject_unknown_mode(self):
        with tempfile.TemporaryDirectory() as folder:
            store = AudienceSettingsStore(Path(folder) / "settings.json")
            with self.assertRaises(ValueError):
                store.save(AudienceSettings(mode="unsupported", source_language="en"))

if __name__=="__main__": unittest.main()
