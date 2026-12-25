import random
import unittest

from experiments.phase7d import Discovery, dominates


class DiscoveryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d = Discovery({"Minion Horde": "evolution"})

    def test_slots(self):
        d = self.d
        group = d.fixed + (("Archer Queen","evolution"),)
        self.assertTrue(d.legal(group))
        self.assertFalse(d.legal(group + (("Skeleton King","base"),)))
        self.assertFalse(d.legal(d.fixed + (("Giant","evolution"),("Zap","evolution"))))

    def test_multiple(self):
        d = Discovery({"Miner":"base","Poison":"base"})
        g, _ = d.grow(random.Random(71),{})
        self.assertEqual(g[:2],d.fixed)
        d.deck(g,d.towers[0])

    def test_conditional(self):
        d = self.d
        for form, other, expected in [("base","Giant",False),("evolution","Giant",True),
                                      ("evolution","Void",False)]:
            links, _ = d.pair(("Minion Horde",form),(other,"base"))
            self.assertEqual(any(p["mechanism"]=="reacquire" for p in links),expected)

    def test_partial(self):
        with self.assertRaises(ValueError):
            self.d.deck(self.d.fixed,self.d.towers[0])
        self.assertIn("air",self.d.routes(self.d.fixed))
        self.assertFalse(dominates((1,2),(2,1)))
        self.assertFalse(dominates((1,2),(1,2)))
