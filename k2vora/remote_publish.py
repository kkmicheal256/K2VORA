"""Secure SFTP deployment for the generated public portal and live audience viewer."""
from __future__ import annotations
from pathlib import Path, PurePosixPath
import posixpath


def publish_directory_sftp(local_directory, host: str, username: str, remote_directory: str,
                           port: int = 22, password: str | None = None,
                           key_filename: str | None = None, client_factory=None) -> int:
    local = Path(local_directory)
    if not local.is_dir():
        raise FileNotFoundError(local)
    if not host.strip() or not username.strip() or not remote_directory.strip():
        raise ValueError("SFTP host, username and remote directory are required.")
    if not password and not key_filename:
        raise ValueError("Provide an SFTP password or a private-key file.")
    if client_factory is None:
        try:
            import paramiko
        except ImportError as exc:
            raise RuntimeError("Install paramiko to enable SFTP publishing.") from exc
        client_factory = paramiko.SSHClient
    client = client_factory()
    # Strict host-key checking: never silently trust an unknown server.
    if hasattr(client, "load_system_host_keys"):
        client.load_system_host_keys()
    if hasattr(client, "set_missing_host_key_policy"):
        try:
            import paramiko
            client.set_missing_host_key_policy(paramiko.RejectPolicy())
        except ImportError:
            pass
    try:
        client.connect(hostname=host.strip(), port=int(port), username=username.strip(),
                       password=password or None, key_filename=key_filename or None,
                       timeout=20, banner_timeout=20, auth_timeout=20)
        sftp = client.open_sftp()
        remote_root = str(PurePosixPath(remote_directory))
        def ensure_directory(path):
            current = ""
            for part in PurePosixPath(path).parts:
                if part == "/":
                    current = "/"
                    continue
                current = posixpath.join(current, part) if current else part
                try:
                    sftp.stat(current)
                except OSError:
                    sftp.mkdir(current)
        ensure_directory(remote_root)
        uploaded = 0
        for source in local.rglob("*"):
            if not source.is_file():
                continue
            relative = source.relative_to(local).as_posix()
            remote_path = posixpath.join(remote_root, relative)
            ensure_directory(posixpath.dirname(remote_path))
            sftp.put(str(source), remote_path)
            uploaded += 1
        sftp.close()
        return uploaded
    finally:
        client.close()



def publish_file_sftp(local_file, host: str, username: str, remote_directory: str,
                      port: int = 22, password: str | None = None,
                      key_filename: str | None = None, client_factory=None) -> str:
    """Publish one changing live-data file without re-uploading portal assets."""
    local = Path(local_file)
    if not local.is_file():
        raise FileNotFoundError(local)
    if not host.strip() or not username.strip() or not remote_directory.strip():
        raise ValueError("SFTP host, username and remote directory are required.")
    if not password and not key_filename:
        raise ValueError("Provide an SFTP password or a private-key file.")
    if client_factory is None:
        try:
            import paramiko
        except ImportError as exc:
            raise RuntimeError("Install paramiko to enable SFTP publishing.") from exc
        client_factory = paramiko.SSHClient
    client = client_factory()
    if hasattr(client, "load_system_host_keys"):
        client.load_system_host_keys()
    if hasattr(client, "set_missing_host_key_policy"):
        try:
            import paramiko
            client.set_missing_host_key_policy(paramiko.RejectPolicy())
        except ImportError:
            pass
    try:
        client.connect(hostname=host.strip(), port=int(port), username=username.strip(),
                       password=password or None, key_filename=key_filename or None,
                       timeout=20, banner_timeout=20, auth_timeout=20)
        sftp = client.open_sftp()
        remote_root = str(PurePosixPath(remote_directory))
        current = ""
        for part in PurePosixPath(remote_root).parts:
            if part == "/":
                current = "/"
                continue
            current = posixpath.join(current, part) if current else part
            try:
                sftp.stat(current)
            except OSError:
                sftp.mkdir(current)
        destination = posixpath.join(remote_root, local.name)
        sftp.put(str(local), destination)
        sftp.close()
        return destination
    finally:
        client.close()
