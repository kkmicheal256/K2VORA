import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from k2vora.production import MediaAssetLibrary, FFmpegStreamOutput, CameraSwitcher, VideoStreamClock

class ProductionInputTests(unittest.TestCase):
    def test_imports_user_graphics_into_managed_folder(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            source=root/"stage.png"
            source.write_bytes(b"fake-image")
            library=MediaAssetLibrary(root/"media")
            imported=library.import_file(source)
            self.assertTrue(imported.exists())
            self.assertEqual(imported.read_bytes(),b"fake-image")
            self.assertEqual(library.list_assets(),[imported])

    def test_rejects_unsupported_media(self):
        with tempfile.TemporaryDirectory() as directory:
            source=Path(directory)/"bad.exe"
            source.write_text("x")
            with self.assertRaises(ValueError):
                MediaAssetLibrary(Path(directory)/"media").import_file(source)

    def test_camera_switcher_can_read_preview_and_program_cameras_independently(self):
        class FakeCapture:
            def __init__(self, value):
                self.value = value
            def read(self):
                return True, self.value
        switcher = CameraSwitcher()
        switcher.captures = {0: FakeCapture("program-frame"), 1: FakeCapture("preview-frame")}
        switcher.active_index = 1
        self.assertEqual(switcher.read_frame(), "preview-frame")
        self.assertEqual(switcher.read_frame(0), "program-frame")
        self.assertEqual(switcher.active_index, 1)


    def test_video_clock_paces_frames_and_repeats_last_frame(self):
        import threading
        received = []
        ready = threading.Event()
        def write(frame):
            received.append(frame)
            if len(received) >= 3:
                ready.set()
        clock = VideoStreamClock(write, fps=100, initial_frame=b"initial")
        clock.start()
        self.assertTrue(ready.wait(1.0))
        clock.stop()
        self.assertGreaterEqual(clock.frames_written, 3)
        self.assertGreater(clock.frames_repeated, 0)
        self.assertTrue(all(frame == b"initial" for frame in received))

    def test_video_clock_drops_oldest_frame_when_queue_is_full(self):
        clock = VideoStreamClock(lambda _frame: None, fps=25, queue_size=1)
        self.assertTrue(clock.submit(b"first"))
        self.assertTrue(clock.submit(b"latest"))
        self.assertEqual(clock.frames_dropped, 1)
        self.assertEqual(clock._queue.get_nowait(), b"latest")

    def test_video_clock_stops_and_surfaces_writer_error(self):
        def fail(_frame):
            raise RuntimeError("video writer failed")
        clock = VideoStreamClock(fail, fps=100, initial_frame=b"frame")
        clock.start()
        for _ in range(100):
            if clock.last_error is not None:
                break
            import time
            time.sleep(0.005)
        clock.stop()
        self.assertIsInstance(clock.last_error, RuntimeError)

    def test_stream_requires_rtmp_url(self):
        stream=FFmpegStreamOutput()
        with self.assertRaises(ValueError):
            stream.start("https://example.com/live",1280,720)

if __name__=="__main__":
    unittest.main()
