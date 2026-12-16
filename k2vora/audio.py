"""Audio input mixer primitives for K2VORA.

Uses sounddevice lazily so the library and tests work without audio hardware.
Provides per-input gain/mute/pan controls and a mixed PCM monitor buffer.
"""
from dataclasses import dataclass, field
from collections import deque
import threading
import time
import numpy as np


@dataclass
class AudioChannel:
    name: str
    device: object = None
    gain: float = 1.0
    pan: float = 0.0
    muted: bool = False
    peak: float = 0.0
    stream: object = None
    latest: object = None
    pending: object = field(default_factory=deque)
    pending_frames: int = 0
    dropped_frames: int = 0


class AudioInputMixer:
    """Multi-input microphone mixer with gain, mute, pan and peak metering."""
    def __init__(self, samplerate=48000, channels=2, max_pending_seconds=2.0):
        self.samplerate = int(samplerate)
        self.channels = int(channels)
        self.max_pending_frames = max(1, int(self.samplerate * float(max_pending_seconds)))
        self.inputs = {}
        self._lock = threading.RLock()
        self.monitor_stream = None

    @staticmethod
    def list_input_devices():
        try:
            import sounddevice as sd
        except ImportError as exc:
            raise RuntimeError("sounddevice is not installed.") from exc
        return [d for d in sd.query_devices() if d.get("max_input_channels", 0) > 0]

    def add_input(self, name, device=None, gain=1.0, pan=0.0):
        if not name or name in self.inputs:
            raise ValueError("Audio input names must be non-empty and unique.")
        channel = AudioChannel(name=name, device=device,
                               gain=max(0.0, min(4.0, float(gain))),
                               pan=max(-1.0, min(1.0, float(pan))))
        self.inputs[name] = channel
        return channel

    def configure(self, name, gain=None, pan=None, muted=None):
        channel = self.inputs[name]
        with self._lock:
            if gain is not None:
                channel.gain = max(0.0, min(4.0, float(gain)))
            if pan is not None:
                channel.pan = max(-1.0, min(1.0, float(pan)))
            if muted is not None:
                channel.muted = bool(muted)

    def start(self, name):
        import sounddevice as sd
        channel = self.inputs[name]
        if channel.stream is not None:
            return
        def callback(indata, frames, timing, status):
            with self._lock:
                data = np.asarray(indata, dtype=np.float32).copy()
                channel.peak = float(np.max(np.abs(data))) if data.size else 0.0
                if channel.muted:
                    data.fill(0)
                else:
                    data *= channel.gain
                if data.ndim == 1:
                    data = data[:, None]
                if data.shape[1] == 1 and self.channels == 2:
                    data = np.repeat(data, 2, axis=1)
                if data.shape[1] >= 2:
                    left = (1.0 - max(0.0, channel.pan))
                    right = (1.0 + min(0.0, channel.pan))
                    data[:, 0] *= left
                    data[:, 1] *= right
                processed = np.clip(data, -1.0, 1.0)
                channel.latest = processed
                chunk = processed.copy()
                channel.pending.append(chunk)
                channel.pending_frames += chunk.shape[0]
                # Keep latency and memory bounded when a device runs faster than
                # the output clock. Discard oldest samples, retaining live audio.
                excess = channel.pending_frames - self.max_pending_frames
                while excess > 0 and channel.pending:
                    oldest = channel.pending.popleft()
                    if oldest.shape[0] <= excess:
                        removed = oldest.shape[0]
                    else:
                        removed = excess
                        channel.pending.appendleft(oldest[removed:].copy())
                    channel.pending_frames -= removed
                    channel.dropped_frames += removed
                    excess -= removed
        channel.stream = sd.InputStream(device=channel.device,
                                        samplerate=self.samplerate,
                                        channels=1, dtype="float32",
                                        callback=callback)
        channel.stream.start()

    def start_all(self):
        started = []
        try:
            for name in self.inputs:
                self.start(name)
                started.append(name)
        except Exception:
            for name in started:
                self.stop(name)
            raise

    def stop(self, name):
        channel = self.inputs[name]
        if channel.stream is not None:
            channel.stream.stop()
            channel.stream.close()
            channel.stream = None
        channel.latest = None
        with self._lock:
            channel.pending.clear()
            channel.pending_frames = 0
        channel.peak = 0.0

    def stop_all(self):
        for name in list(self.inputs):
            self.stop(name)

    def mix_latest(self, consume=False):
        """Return latest mixed PCM; optionally clear blocks after consuming."""
        with self._lock:
            blocks = [c.latest for c in self.inputs.values()
                      if not c.muted and c.latest is not None]
            if not blocks:
                return np.zeros((0, self.channels), dtype=np.float32)
            frames = min(block.shape[0] for block in blocks)
            mixed = np.zeros((frames, self.channels), dtype=np.float32)
            for channel in self.inputs.values():
                block = channel.latest
                if channel.muted or block is None:
                    continue
                data = block[:frames]
                if data.shape[1] == 1 and self.channels == 2:
                    data = np.repeat(data, 2, axis=1)
                mixed += data[:, :self.channels]
                if consume:
                    channel.latest = None
            return np.clip(mixed, -1.0, 1.0)

    def stream_block(self, frame_count):
        """Mix exactly one output block from queued capture data.

        Capture callbacks can arrive in smaller chunks than the stream clock.
        Keep those chunks in FIFO order rather than overwriting them; pad only
        when a device has not supplied enough samples for this output interval.
        """
        frame_count = max(1, int(frame_count))
        mixed = np.zeros((frame_count, self.channels), dtype=np.float32)
        with self._lock:
            for channel in self.inputs.values():
                if channel.muted:
                    channel.pending.clear()
                    channel.pending_frames = 0
                    channel.latest = None
                    continue
                remaining = frame_count
                offset = 0
                while remaining > 0 and channel.pending:
                    data = channel.pending.popleft()
                    take = min(remaining, data.shape[0])
                    channel.pending_frames = max(0, channel.pending_frames - take)
                    if data.ndim == 1:
                        data = data[:, None]
                    width = min(self.channels, data.shape[1])
                    mixed[offset:offset + take, :width] += data[:take, :width]
                    offset += take
                    remaining -= take
                    if take < data.shape[0]:
                        remainder = data[take:].copy()
                        channel.pending.appendleft(remainder)
                        channel.pending_frames += remainder.shape[0]
                # Any unfilled samples remain silence for this channel.
        return np.clip(mixed, -1.0, 1.0)

    def start_monitor(self, device=None):
        """Play the mixed microphone signal to a selected/default output device."""
        import sounddevice as sd
        if self.monitor_stream is not None:
            return
        def callback(outdata, frames, timing, status):
            mixed = self.mix_latest()
            outdata.fill(0)
            if mixed.size:
                count = min(frames, mixed.shape[0])
                outdata[:count, :self.channels] = mixed[:count, :self.channels]
        self.monitor_stream = sd.OutputStream(device=device,
                                              samplerate=self.samplerate,
                                              channels=self.channels,
                                              dtype="float32",
                                              callback=callback)
        self.monitor_stream.start()

    def stop_monitor(self):
        if self.monitor_stream is not None:
            self.monitor_stream.stop()
            self.monitor_stream.close()
            self.monitor_stream = None

    def meters(self):
        with self._lock:
            return {name: channel.peak for name, channel in self.inputs.items()}


class AudioStreamClock:
    """Drives fixed-size PCM blocks from a monotonic worker-thread clock.

    The callback must be non-blocking. A late tick is rebased instead of
    emitting a burst of back-to-back blocks that would overload the encoder.
    """
    def __init__(self, mixer, write_block, interval=0.02):
        self.mixer = mixer
        self.write_block = write_block
        self.interval = max(0.001, float(interval))
        self.frame_count = max(1, round(self.mixer.samplerate * self.interval))
        self._stop_event = threading.Event()
        self._thread = None
        self.last_error = None
        self.blocks_written = 0
        self.late_ticks = 0

    @property
    def running(self):
        return self._thread is not None and self._thread.is_alive()

    def start(self):
        if self.running:
            return
        self._stop_event.clear()
        self.last_error = None
        self.blocks_written = 0
        self.late_ticks = 0
        self._thread = threading.Thread(
            target=self._run, daemon=True, name="K2VORA-audio-clock"
        )
        self._thread.start()

    def _run(self):
        deadline = time.monotonic()
        while not self._stop_event.is_set():
            remaining = deadline - time.monotonic()
            if remaining > 0 and self._stop_event.wait(remaining):
                break
            now = time.monotonic()
            if now - deadline > self.interval:
                self.late_ticks += 1
                deadline = now
            try:
                block = self.mixer.stream_block(self.frame_count)
                self.write_block(block)
                self.blocks_written += 1
            except Exception as exc:
                self.last_error = exc
                self._stop_event.set()
                break
            deadline += self.interval

    def stop(self, timeout=2.0):
        self._stop_event.set()
        thread = self._thread
        if thread is not None and thread is not threading.current_thread():
            thread.join(timeout=max(0.0, float(timeout)))
        if thread is not None and not thread.is_alive():
            self._thread = None
