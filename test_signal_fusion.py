import unittest
from signal_fusion import robust_z, fuse_grid, rank_moments, escalation_qc
from smart_signals import niche_classify

class T(unittest.TestCase):
    def test_robust_z_outlier(self):
        z = robust_z([1,1,1,1,10])
        self.assertGreater(z[-1], 2)
    def test_fuse_and_rank(self):
        grid=[{"t":i*0.5,"loudness":-30,"scene":0,"words":1,"emotion":0} for i in range(40)]
        for i in range(10,16):
            grid[i].update(loudness=-8, scene=0.9, words=4, emotion=3)
        fused=fuse_grid(grid)
        moments=rank_moments(fused, duration=20, window=5)
        self.assertTrue(moments and 3 <= moments[0]["start"] <= 8)
    def test_escalation(self):
        good=["You lost the derby again?","But rival scored in last minute!","Therefore captain called them, nobody picked.","Wait, you benched our best player yourself!"]
        bad=["Hello everyone welcome","Today we talk football","It was a match","Thanks for watching"]
        self.assertGreater(escalation_qc(good)["score"], escalation_qc(bad)["score"]+20)
    def test_football_drama_pillar(self):
        n=niche_classify("fictional football derby locker room captain roast rival")
        self.assertEqual(n["niche"],"football_drama"); self.assertTrue(n["pillar"])
if __name__=="__main__": unittest.main()
