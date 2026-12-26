import unittest
from partes import parts
from estilos import clock

class Division(unittest.TestCase):
    def test_exact(self):
        expected=[(i*60,60) for i in range(10)]
        self.assertEqual(parts(600000,60),expected)
        self.assertEqual(parts(600000,10,True),expected)

    def test_tail(self):
        self.assertEqual(parts(17500,8),[(0,8),(8,8),(16,1.5)])
        self.assertEqual(parts(17500,8,False,False),[(0,8),(8,8)])
        self.assertEqual(parts(2900,60),[(0,2.9)])

    def test_count(self):
        for n in (1,2,3,7,10,99):
            chunks=parts(601321,n,True)
            self.assertEqual(len(chunks),n)
            self.assertEqual(sum(round(d*1000) for _,d in chunks),601321)
            for (a,b),(c,_) in zip(chunks,chunks[1:]):
                self.assertEqual(round(1000*(a+b)),round(1000*c))

    def test_invalid(self):
        for args in [(0,1),(10,0),(1000,2,True),(6000000,1)]:
            with self.assertRaises(ValueError):parts(*args)

    def test_hour(self):
        self.assertEqual(clock(3661230),'1:01:01.23')

if __name__=='__main__':unittest.main()
