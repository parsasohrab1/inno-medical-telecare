import unittest,sys
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from run import windows
class TestProtocol(unittest.TestCase):
    def test_strictly_past(self):
        x,y=windows([1,2,3,4,5])
        self.assertTrue(np.allclose(x[0],[1,2,3,1,1,2]))
        self.assertTrue(np.allclose(y,[4,5]))
    def test_short_patient(self):
        x,y=windows([1,2,3]);self.assertEqual(x.shape,(0,6));self.assertEqual(len(y),0)
if __name__=="__main__":unittest.main()
