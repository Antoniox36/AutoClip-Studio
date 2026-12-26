import unittest
from montaje import rearrange,validate
from doblaje import sentences
from formato import dimensions

class Timeline(unittest.TestCase):
    def test_reorder_and_trim(self):
        cues=[[0,2000,[[0,'red'],[1000,' omitted']]],[2000,4000,[[2000,'blue']]]]
        self.assertEqual(rearrange(cues,[[2000,4000],[0,1000]]),
            [[0,2000,[[0,'blue']]],[2000,3000,[[2000,'red']]]])
        self.assertEqual(len(cues[0][2]),2)

    def test_invalid_cut(self):
        for edits in [[],[[-1,2000]],[[50,50]],[[0,4000]],[[0,100]]*65]:
            with self.assertRaises(ValueError):
                validate(edits,2000)

    def test_voice_pauses(self):
        cues=[[0,400,[[0,'Buenos']]],[500,950,[[500,'días.']]],[1000,1700,[[1000,'Hola']]]]
        self.assertEqual(sentences(cues),[[0,950,'Buenos días.'],[1000,1700,'Hola']])

    def test_export(self):
        self.assertEqual([dimensions((i,1),None,None) for i in range(4)],
                         [(720,1280),(1280,720),(720,720),(720,900)])

if __name__=='__main__':unittest.main()
