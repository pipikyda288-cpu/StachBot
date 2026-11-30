import unittest
import numpy as np
from matching import unique_match
class TestMatching(unittest.TestCase):
    def test_unique(self):
        r=np.random.default_rng(42); a=r.integers(0,256,(160,200),dtype=np.uint8); t=a[50:70,80:110].copy()
        score,x,y=unique_match(a,t);self.assertGreater(score,.99);self.assertEqual((x,y),(80,50))
    def test_duplicate(self):
        r=np.random.default_rng(43);a=r.integers(0,256,(160,200),dtype=np.uint8);t=a[50:70,80:110].copy();a[100:120,130:160]=t
        self.assertLess(unique_match(a,t)[0],0)
if __name__=='__main__':unittest.main()
