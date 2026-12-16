"""Production input helpers for K2VORA.

Camera/video capture is optional and uses OpenCV. Imported assets are copied into
K2VORA's managed media folder. RTMP output uses an installed FFmpeg executable.
"""
from pathlib import Path
import shutil
import subprocess
import shutil
import time
import socket
import queue
import threading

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
        self.ffmpeg = shutil.which(ffmpeg) or ffmpeg
        if ffmpeg == "ffmpeg" and self.ffmpeg == "ffmpeg":
            try:
                import imageio_ffmpeg
                self.ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
            except Exception:
                # Keep the PATH fallback and provide a clear message when streaming starts.
                pass
        self.process = None
        self.width = 0
        self.height = 0
        self._audio_queue = None
        self._audio_thread = None
        self._audio_stop = threading.Event()
        self._audio_socket = None
        self.audio_channels = 2
        self.samplerate = 48000
        self.audio_chunks_dropped = 0
        self.audio_chunks_sent = 0
        self.audio_queue_high_water = 0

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


    def start_av(self, url, width, height, fps=25, bitrate="4500k", samplerate=48000, audio_channels=2):
        """Start raw-video plus PCM-audio RTMP muxing through FFmpeg."""
        if not url.startswith(("rtmp://", "rtmps://")):
            raise ValueError("Stream destination must begin with rtmp:// or rtmps://.")
        self.stop()
        self.width, self.height = int(width), int(height)
        self.samplerate = int(samplerate)
        self.audio_channels = int(audio_channels)
        if self.samplerate <= 0 or self.audio_channels <= 0:
            raise ValueError("Audio sample rate and channel count must be positive.")
        self.audio_chunks_dropped = 0
        self.audio_chunks_sent = 0
        self.audio_queue_high_water = 0
        probe = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]
        probe.close()
        audio_url = f"tcp://127.0.0.1:{port}?listen=1"
        command = [
            self.ffmpeg, "-hide_banner", "-loglevel", "error",
            "-thread_queue_size", "512",
            "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{self.width}x{self.height}",
            "-r", str(int(fps)), "-i", "-",
            "-thread_queue_size", "512", "-f", "f32le", "-ar", str(int(samplerate)),
            "-ac", str(int(audio_channels)), "-i", audio_url,
            "-map", "0:v:0", "-map", "1:a:0",
            "-c:v", "libx264", "-preset", "veryfast", "-tune", "zerolatency",
            "-pix_fmt", "yuv420p", "-b:v", bitrate,
            "-c:a", "aac", "-b:a", "160k", "-ar", str(int(samplerate)),
            "-f", "flv", url,
        ]
        try:
            self.process = subprocess.Popen(command, stdin=subprocess.PIPE,
                                             stdout=subprocess.DEVNULL,
                                             stderr=subprocess.DEVNULL, bufsize=0)
        except FileNotFoundError as exc:
            self.process = None
            raise RuntimeError("FFmpeg was not found. Install FFmpeg and add it to PATH.") from exc
        self._audio_queue = queue.Queue(maxsize=100)
        self._audio_stop.clear()
        self._audio_thread = threading.Thread(target=self._send_audio, args=(port,),
                                               daemon=True, name="K2VORA-FFmpeg-audio")
        self._audio_thread.start()
        return True

    def _send_audio(self, port):
        connection = None
        deadline = time.monotonic() + 15
        while not self._audio_stop.is_set() and time.monotonic() < deadline:
            try:
                connection = socket.create_connection(("127.0.0.1", port), timeout=0.5)
                connection.settimeout(1.0)
                self._audio_socket = connection
                break
            except OSError:
                if self.process is None or self.process.poll() is not None:
                    return
                time.sleep(0.1)
        if connection is None:
            return
        try:
            while not self._audio_stop.is_set():
                try:
                    chunk = self._audio_queue.get(timeout=0.2)
                except queue.Empty:
                    continue
                if chunk is None:
                    break
                connection.sendall(chunk)
                self.audio_chunks_sent += 1
        except OSError:
            pass
        finally:
            try:
                connection.close()
            except OSError:
                pass
            self._audio_socket = None

    def write_audio(self, pcm_bytes):
        """Queue interleaved float32 PCM bytes for the active A/V stream."""
        if not self.running or self._audio_queue is None:
            raise RuntimeError("Audio/video streaming is not running.")
        if not pcm_bytes:
            return
        frame_bytes = self.audio_channels * 4
        if len(pcm_bytes) % frame_bytes:
            raise ValueError("PCM audio must contain complete interleaved float32 frames.")
        try:
            self._audio_queue.put_nowait(bytes(pcm_bytes))
            self.audio_queue_high_water = max(self.audio_queue_high_water, self._audio_queue.qsize())
        except queue.Full:
            try:
                self._audio_queue.get_nowait()
            except queue.Empty:
                pass
            else:
                self.audio_chunks_dropped += 1
            try:
                self._audio_queue.put_nowait(bytes(pcm_bytes))
                self.audio_queue_high_water = max(self.audio_queue_high_water, self._audio_queue.qsize())
            except queue.Full:
                self.audio_chunks_dropped += 1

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
        self._audio_stop.set()
        if self._audio_queue is not None:
            try:
                self._audio_queue.put_nowait(None)
            except queue.Full:
                pass
        if self._audio_socket is not None:
            try:
                self._audio_socket.shutdown(socket.SHUT_RDWR)
                self._audio_socket.close()
            except OSError:
                pass
            self._audio_socket = None
        if self._audio_thread is not None and self._audio_thread is not threading.current_thread():
            self._audio_thread.join(timeout=1.5)
        self._audio_thread = None
        self._audio_queue = None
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

    def read_frame(self, index=None):
        capture = self.captures.get(self.active_index if index is None else int(index))
        if capture is None:
            return None
        ok, frame = capture.read()
        return frame if ok else None

    def close(self):
        for capture in self.captures.values():
            capture.release()
        self.captures.clear()
        self.active_index = None


class VideoStreamClock:
    """Paces raw video writes on a monotonic clock, independent of the UI timer.

    The UI thread submits immutable frame bytes. A bounded queue drops the
    oldest pending frame under load; when capture is late, the worker repeats
    the last frame so FFmpeg still receives a steady nominal frame cadence.
    """
    def __init__(self, writer, fps=25, initial_frame=None, queue_size=4):
        if fps <= 0:
            raise ValueError("Video frame rate must be positive.")
        if queue_size < 1:
            raise ValueError("Video queue size must be at least one.")
        self.writer = writer
        self.fps = float(fps)
        self.interval = 1.0 / self.fps
        self._queue = queue.Queue(maxsize=int(queue_size))
        self._last_frame = initial_frame
        self._stop = threading.Event()
        self._thread = None
        self._lock = threading.Lock()
        self.frames_written = 0
        self.frames_repeated = 0
        self.frames_dropped = 0
        self.last_error = None

    @property
    def running(self):
        return self._thread is not None and self._thread.is_alive()

    def submit(self, frame):
        if not isinstance(frame, (bytes, bytearray, memoryview)):
            raise TypeError("Video frames must be bytes-like.")
        frame = bytes(frame)
        if self._stop.is_set():
            return False
        try:
            self._queue.put_nowait(frame)
        except queue.Full:
            try:
                self._queue.get_nowait()
                with self._lock:
                    self.frames_dropped += 1
            except queue.Empty:
                pass
            try:
                self._queue.put_nowait(frame)
            except queue.Full:
                with self._lock:
                    self.frames_dropped += 1
                return False
        return True

    def start(self):
        if self.running:
            return
        self._stop.clear()
        self.last_error = None
        self._thread = threading.Thread(target=self._run, name="K2VORA-VideoClock", daemon=True)
        self._thread.start()

    def _run(self):
        deadline = time.monotonic()
        while not self._stop.is_set():
            delay = deadline - time.monotonic()
            if delay > 0 and self._stop.wait(delay):
                break
            try:
                try:
                    frame = self._queue.get_nowait()
                    self._last_frame = frame
                except queue.Empty:
                    frame = self._last_frame
                    if frame is None:
                        deadline += self.interval
                        continue
                    with self._lock:
                        self.frames_repeated += 1
                self.writer(frame)
                with self._lock:
                    self.frames_written += 1
            except Exception as exc:
                self.last_error = exc
                self._stop.set()
                break
            now = time.monotonic()
            deadline += self.interval
            if deadline <= now:
                deadline = now + self.interval

    def stop(self, timeout=2.0):
        self._stop.set()
        thread = self._thread
        if thread is not None and thread is not threading.current_thread():
            thread.join(timeout=max(0.0, timeout))
        if thread is None or not thread.is_alive():
            self._thread = None

