import tempfile
import unittest
from pathlib import Path
from k2vora.auth import AuthStore


class AuthTests(unittest.TestCase):
    def test_create_and_authenticate_user(self):
        with tempfile.TemporaryDirectory() as folder:
            store = AuthStore(Path(folder) / "users.sqlite")
            self.assertFalse(store.has_users())
            store.create_user("admin", "Long-Strong-Password-2026!", "admin")
            user = store.authenticate("admin", "Long-Strong-Password-2026!")
            self.assertEqual(user["role"], "admin")
            self.assertTrue(store.has_users())
            self.assertIsNone(store.authenticate("admin", "wrong-password"))

    def test_password_and_role_validation(self):
        with tempfile.TemporaryDirectory() as folder:
            store = AuthStore(Path(folder) / "users.sqlite")
            with self.assertRaises(ValueError):
                store.create_user("ad", "short", "admin")
            with self.assertRaises(ValueError):
                store.create_user("operator", "Long-Strong-Password-2026!", "root")


if __name__ == "__main__":
    unittest.main()
