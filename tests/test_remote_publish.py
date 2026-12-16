import tempfile
import unittest
from pathlib import Path
from k2vora.remote_publish import publish_directory_sftp, publish_file_sftp


class FakeSFTP:
    def __init__(self):
        self.dirs = {"/"}
        self.uploads = []
    def stat(self, path):
        if path not in self.dirs:
            raise FileNotFoundError(path)
    def mkdir(self, path):
        self.dirs.add(path)
    def put(self, local, remote):
        self.uploads.append((local, remote))
    def close(self):
        pass


class FakeSSH:
    def __init__(self):
        self.sftp = FakeSFTP()
        self.closed = False
    def load_system_host_keys(self):
        pass
    def set_missing_host_key_policy(self, policy):
        pass
    def connect(self, **kwargs):
        self.connected = kwargs
    def open_sftp(self):
        return self.sftp
    def close(self):
        self.closed = True


class RemotePublishTests(unittest.TestCase):
    def test_uploads_files_to_remote_directory(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "index.html").write_text("hello", encoding="utf-8")
            (root / "nested").mkdir()
            (root / "nested" / "audience-live.json").write_text("{}", encoding="utf-8")
            ssh = FakeSSH()
            count = publish_directory_sftp(root, "host.example", "operator", "/public_html",
                                           password="secret", client_factory=lambda: ssh)
            self.assertEqual(count, 2)
            self.assertEqual(len(ssh.sftp.uploads), 2)
            self.assertTrue(ssh.closed)

    def test_publishes_single_live_file(self):
        with tempfile.TemporaryDirectory() as folder:
            live = Path(folder) / "audience-live.json"
            live.write_text('{"original_text":"Hello"}', encoding="utf-8")
            ssh = FakeSSH()
            remote = publish_file_sftp(live, "host.example", "operator", "/public_html",
                                       password="secret", client_factory=lambda: ssh)
            self.assertEqual(remote, "/public_html/audience-live.json")
            self.assertEqual(len(ssh.sftp.uploads), 1)
            self.assertTrue(ssh.closed)

    def test_requires_credentials(self):
        with tempfile.TemporaryDirectory() as folder:
            with self.assertRaises(ValueError):
                publish_directory_sftp(folder, "host", "user", "/public_html",
                                       client_factory=FakeSSH)


if __name__ == "__main__":
    unittest.main()
