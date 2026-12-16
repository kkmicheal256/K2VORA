import unittest
import numpy as np
import queue
from k2vora.production import FFmpegStreamOutput
from k2vora.audio import AudioInputMixer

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

    def test_ffmpeg_audio_queue_accepts_pcm_without_blocking(self):
        class RunningProcess:
            def poll(self):
                return None
        output=FFmpegStreamOutput()
        output.process=RunningProcess()
        output._audio_queue=queue.Queue(maxsize=2)
        pcm=b"\\x00\\x00\\x80?"
        output.write_audio(pcm)
        self.assertEqual(output._audio_queue.get_nowait(),pcm)
        output.process=None

if __name__=="__main__":
    unittest.main()
