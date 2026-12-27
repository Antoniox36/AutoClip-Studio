import unittest
from pistas import Session, Clip, load_tracks

class Multitrack(unittest.TestCase):
    def setUp(self):
        self.s = Session()
        self.s.parts = [[0,5000]]
        self.s.source = 5000
        self.c = Clip('C:/media/room.wav',500,3000,1,45)

    def test_cut_audio_does_not_cut_picture(self):
        self.s.record_add(self.c)
        self.s.position = 1500
        self.s.apply_edit('split')
        self.assertEqual(self.s.parts,[[0,5000]])
        self.assertEqual(self.s.clips[1].offset,1000)
        self.assertEqual(self.s.clips[1].duration,2000)
        self.assertEqual(self.s.clips[1].start,1500)
        self.assertEqual(load_tracks(self.s.data()),self.s.clips)

    def test_independent_tracks(self):
        self.s.record_add(self.c)
        self.s.selected = None
        self.s.position = 1500
        self.s.apply_edit('split')
        self.s.reorder(0)
        self.assertEqual(self.s.parts,[[1500,5000],[0,1500]])
        self.assertEqual(self.s.clips,[self.c])

    def test_history(self):
        self.s.record_add(self.c)
        self.s.apply_edit('delete')
        self.s.apply_edit('undo')
        self.assertEqual(self.s.clips,[self.c])
        self.s.apply_edit('redo')
        self.assertFalse(self.s.clips)

    def test_limits(self):
        for url in ('https://invalid/audio.wav','relative.mp3','C:/media/image.png'):
            with self.assertRaises(ValueError):
                Clip(url,0,50,0)
        with self.assertRaises(ValueError):
            load_tracks([{}]*33)

if __name__ == '__main__':
    unittest.main()
