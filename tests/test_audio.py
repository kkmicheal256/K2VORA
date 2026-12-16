import unittest
import numpy as np
import queue
from k2vora.production import FFmpegStreamOutput
from k2vora.audio import AudioInputMixer, AudioStreamClock

class AudioMixerTests(unittest.TestCase):
    def test_channel_gain_mute_and_pan_bounds(self):
        mixer=AudioInputMixer()
        channel=mixer.add_input("Main microphone",gain=7,pan=-3)
        self.assertEqual(channel.gain,4.0)
        self.assertEqual(channel.pan,-1.0)
        mixer.configure("Main microphone",gain=1.5,pan=0.5,muted=True)
        self.assertEqual(channel.gain,1.5)
        self.assertTrue(channel.muted)

    def test_mixes_and_clips_latest_stereo_blocks(self):
        mixer=AudioInputMixer()
        a=mixer.add_input("Mic 1")
        b=mixer.add_input("Mic 2")
        a.latest=np.ones((4,2),dtype=np.float32)*0.8
        b.latest=np.ones((4,2),dtype=np.float32)*0.6
        mixed=mixer.mix_latest()
        self.assertEqual(mixed.shape,(4,2))
        self.assertTrue(np.allclose(mixed,1.0))

    def test_mute_excludes_channel_from_mix(self):
        mixer=AudioInputMixer()
        a=mixer.add_input("Mic")
        a.latest=np.ones((2,2),dtype=np.float32)*0.5
        mixer.configure("Mic",muted=True)
        self.assertEqual(mixer.mix_latest().shape,(0,2))

    def test_consume_mix_clears_captured_audio_blocks(self):
        mixer=AudioInputMixer()
        channel=mixer.add_input("Mic")
        channel.latest=np.ones((8,2),dtype=np.float32)*0.25
        result=mixer.mix_latest(consume=True)
        self.assertEqual(result.shape,(8,2))
        self.assertEqual(len(channel.pending),0)
        self.assertEqual(mixer.mix_latest().shape,(0,2))

    def test_stream_block_pads_capture_gaps_with_silence(self):
        mixer=AudioInputMixer(samplerate=48000,channels=2)
        channel=mixer.add_input("Mic")
        channel.pending.append(np.ones((300,2),dtype=np.float32)*0.5)
        block=mixer.stream_block(960)
        self.assertEqual(block.shape,(960,2))
        self.assertTrue(np.allclose(block[:300],0.5))
        self.assertTrue(np.allclose(block[300:],0.0))
        self.assertIsNone(channel.latest)
        silence=mixer.stream_block(960)
        self.assertEqual(silence.shape,(960,2))
        self.assertTrue(np.allclose(silence,0.0))

    def test_stream_block_preserves_multiple_short_capture_chunks(self):
        mixer=AudioInputMixer(samplerate=48000,channels=2)
        channel=mixer.add_input("Mic")
        channel.pending.append(np.ones((320,2),dtype=np.float32)*0.2)
        channel.pending.append(np.ones((320,2),dtype=np.float32)*0.4)
        first=mixer.stream_block(480)
        self.assertEqual(first.shape,(480,2))
        self.assertTrue(np.allclose(first[:320],0.2))
        self.assertTrue(np.allclose(first[320:],0.4))
        second=mixer.stream_block(480)
        self.assertTrue(np.allclose(second[:160],0.4))
        self.assertTrue(np.allclose(second[160:],0.0))


    def test_audio_capture_queue_is_bounded_and_drops_oldest_samples(self):
        mixer=AudioInputMixer(samplerate=1000,channels=2,max_pending_seconds=0.5)
        channel=mixer.add_input("Mic")
        channel.pending.append(np.ones((400,2),dtype=np.float32)*0.1)
        channel.pending_frames=400
        channel.pending.append(np.ones((300,2),dtype=np.float32)*0.7)
        channel.pending_frames += 300
        # Simulate the callback's bounded-queue policy through a capture callback.
        # A fake stream lets the callback be invoked without audio hardware.
        import sys, types
        class FakeInputStream:
            def __init__(self, **kwargs):
                self.callback=kwargs["callback"]
                self.kwargs=kwargs
            def start(self):
                self.callback(np.ones((300,1),dtype=np.float32)*0.4,300,None,None)
            def stop(self): pass
            def close(self): pass
        fake_sd=types.SimpleNamespace(InputStream=FakeInputStream)
        previous=sys.modules.get("sounddevice")
        sys.modules["sounddevice"]=fake_sd
        try:
            mixer.start("Mic")
        finally:
            if previous is None:
                sys.modules.pop("sounddevice",None)
            else:
                sys.modules["sounddevice"]=previous
        self.assertLessEqual(channel.pending_frames,mixer.max_pending_frames)
        self.assertEqual(channel.dropped_frames,500)
        block=mixer.stream_block(500)
        self.assertEqual(block.shape,(500,2))
        self.assertTrue(np.allclose(block[:200],0.7))
        self.assertTrue(np.allclose(block[200:],0.4))
        self.assertEqual(channel.pending_frames,0)

    def test_audio_stream_clock_emits_fixed_blocks_and_stops(self):
        import threading
        mixer=AudioInputMixer(samplerate=1000,channels=2)
        received=[]
        reached=threading.Event()
        def write(block):
            received.append(block.copy())
            if len(received) >= 3:
                reached.set()
        clock=AudioStreamClock(mixer,write,interval=0.01)
        clock.start()
        self.assertTrue(reached.wait(1.0))
        clock.stop()
        self.assertFalse(clock.running)
        self.assertGreaterEqual(len(received),3)
        self.assertTrue(all(block.shape == (10,2) for block in received))

    def test_audio_stream_clock_stops_on_writer_error(self):
        mixer=AudioInputMixer(samplerate=1000,channels=2)
        def fail(_block):
            raise RuntimeError("writer unavailable")
        clock=AudioStreamClock(mixer,fail,interval=0.01)
        clock.start()
        for _ in range(100):
            if clock.last_error is not None:
                break
            import time
            time.sleep(0.005)
        clock.stop()
        self.assertIsInstance(clock.last_error,RuntimeError)

    def test_ffmpeg_audio_queue_accepts_pcm_without_blocking(self):
        class RunningProcess:
            def poll(self):
                return None
        output=FFmpegStreamOutput()
        output.process=RunningProcess()
        output._audio_queue=queue.Queue(maxsize=2)
        pcm=b"12345678"
        output.write_audio(pcm)
        self.assertEqual(output._audio_queue.get_nowait(),pcm)
        output.process=None

    def test_ffmpeg_audio_queue_counts_dropped_chunks_when_full(self):
        class RunningProcess:
            def poll(self):
                return None
        output=FFmpegStreamOutput()
        output.process=RunningProcess()
        output._audio_queue=queue.Queue(maxsize=2)
        output.write_audio(b"12345678")
        output.write_audio(b"abcdefgh")
        output.write_audio(b"ABCDEFGH")
        self.assertEqual(output.audio_chunks_dropped,1)
        self.assertEqual(output.audio_queue_high_water,2)
        self.assertEqual(output._audio_queue.get_nowait(),b"abcdefgh")
        self.assertEqual(output._audio_queue.get_nowait(),b"ABCDEFGH")
        output.process=None

    def test_ffmpeg_audio_queue_rejects_partial_pcm_frame(self):
        class RunningProcess:
            def poll(self):
                return None
        output=FFmpegStreamOutput()
        output.process=RunningProcess()
        output._audio_queue=queue.Queue(maxsize=2)
        with self.assertRaises(ValueError):
            output.write_audio(b"1234567")
        self.assertEqual(output._audio_queue.qsize(),0)
        output.process=None

if __name__=="__main__":
    unittest.main()
