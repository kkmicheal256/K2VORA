import tempfile, unittest
from pathlib import Path
from k2vora.ministry import (ChurchProfile, ChurchProfileStore, AudienceLanguageMode,
                             audience_payload)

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

if __name__=="__main__": unittest.main()
