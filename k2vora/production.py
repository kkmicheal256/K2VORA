"""Production input helpers for K2VORA.

Camera/video capture is optional and uses OpenCV. Imported assets are copied into
K2VORA's managed media folder. RTMP output uses an installed FFmpeg executable.
"""
from pathlib import Path
import shutil
import subprocess
import time

class MediaAssetLibrary:
    """Copies user-selected graphics/video into a managed, persistent folder."""
    IMAGE_SUFFIXES = {".png", ".jpg", ".jpeg", ".webp", ".bmp"}
    VIDEO_SUFFIXES = {".mp4", ".mov", ".mkv", ".avi", ".webm"}

    def __init__(self, directory):
        self.directory = Path(directory)
        self.directory.mkdir(parents=True, exist_ok=True)

    def import_file(self, source):
        source = Path(source)
        suffix = source.suffix.lower()
        if suffix not in self.IMAGE_SUFFIXES | self.VIDEO_SUFFIXES:
            raise ValueError("Choose an image or video file (PNG, JPG, WEBP, MP4, MOV, MKV, AVI or WEBM).")
        if not source.is_file():
            raise FileNotFoundError(source)
        target = self.directory / source.name
        if target.exists():
            target = self.directory / (source.stem + "-" + str(int(time.time())) + suffix)
        shutil.copy2(source, target)
        return target

    def list_assets(self):
        return sorted((p for p in self.directory.iterdir() if p.is_file()
                       and p.suffix.lower() in self.IMAGE_SUFFIXES | self.VIDEO_SUFFIXES),
                      key=lambda p: p.name.lower())


class CameraInput:
    """Small OpenCV camera/video reader; caller polls read_frame on a Qt timer."""
    def __init__(self):
        self.capture = None
        self.source = None

    def open(self, source=0):
        self.close()
        try:
            import cv2
        except ImportError as exc:
            raise RuntimeError("OpenCV is not installed. Install requirements.txt.") from exc
        capture = cv2.VideoCapture(source)
        if not capture.isOpened():
            capture.release()
            raise RuntimeError("Could not open camera or video source: " + str(source))
        self.capture = capture
        self.source = source
        return True

    def read_frame(self):
        if self.capture is None:
            return None
        ok, frame = self.capture.read()
        if not ok:
            # Loop local video files; physical cameras remain open awaiting frames.
            if isinstance(self.source, str):
                import cv2
                self.capture.set(cv2.CAP_PROP_POS_FRAMES, 0)
                ok, frame = self.capture.read()
            if not ok:
                return None
        return frame

    def close(self):
        if self.capture is not None:
            self.capture.release()
        self.capture = None
        self.source = None


class FFmpegStreamOutput:
    """Pushes RGBA frames to an RTMP/RTMPS endpoint through FFmpeg stdin."""
    def __init__(self, ffmpeg="ffmpeg"):
        self.ffmpeg = ffmpeg
        self.process = None
        self.width = 0
        self.height = 0

    @property
    def running(self):
        return self.process is not None and self.process.poll() is None

    def start(self, url, width, height, fps=25, bitrate="4500k"):
        if not url.startswith(("rtmp://", "rtmps://")):
            raise ValueError("Stream destination must begin with rtmp:// or rtmps://.")
        self.stop()
        self.width, self.height = int(width), int(height)
        command = [
            self.ffmpeg, "-hide_banner", "-loglevel", "error",
            "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{self.width}x{self.height}",
            "-r", str(int(fps)), "-i", "-", "-an", "-c:v", "libx264",
            "-preset", "veryfast", "-tune", "zerolatency", "-pix_fmt", "yuv420p",
            "-b:v", bitrate, "-f", "flv", url,
        ]
        try:
            self.process = subprocess.Popen(command, stdin=subprocess.PIPE,
                                             stdout=subprocess.DEVNULL,
                                             stderr=subprocess.DEVNULL, bufsize=0)
        except FileNotFoundError as exc:
            self.process = None
            raise RuntimeError("FFmpeg was not found. Install FFmpeg and add it to PATH.") from exc
        return True

    def write_frame(self, rgba_bytes):
        if not self.running:
            raise RuntimeError("Streaming process is not running.")
        expected = self.width * self.height * 4
        if len(rgba_bytes) != expected:
            raise ValueError(f"Expected {expected} RGBA bytes, received {len(rgba_bytes)}.")
        try:
            self.process.stdin.write(rgba_bytes)
        except (BrokenPipeError, OSError) as exc:
            code = self.process.poll()
            raise RuntimeError(f"FFmpeg stream stopped (exit code {code}).") from exc

    def stop(self):
        if self.process is not None:
            try:
                if self.process.stdin:
                    self.process.stdin.close()
                self.process.wait(timeout=5)
            except Exception:
                self.process.kill()
                self.process.wait()
            self.process = None


class CameraSwitcher:
    """Keeps several physical cameras open and switches the active program source."""
    def __init__(self):
        self.captures = {}
        self.active_index = None

    def open_cameras(self, indices=(0, 1, 2, 3)):
        self.close()
        try:
            import cv2
        except ImportError as exc:
            raise RuntimeError("OpenCV is not installed.") from exc
        for index in indices:
            capture = cv2.VideoCapture(int(index))
            if capture.isOpened():
                self.captures[int(index)] = capture
            else:
                capture.release()
        if not self.captures:
            raise RuntimeError("No camera could be opened. Check permissions and connections.")
        self.active_index = next(iter(self.captures))
        return list(self.captures)

    def select(self, index):
        index = int(index)
        if index not in self.captures:
            raise ValueError("That camera is not currently connected.")
        self.active_index = index

    def read_frame(self):
        capture = self.captures.get(self.active_index)
        if capture is None:
            return None
        ok, frame = capture.read()
        return frame if ok else None

    def close(self):
        for capture in self.captures.values():
            capture.release()
        self.captures.clear()
        self.active_index = None
