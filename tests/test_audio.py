import unittest
import numpy as np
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

if __name__=="__main__":
    unittest.main()
