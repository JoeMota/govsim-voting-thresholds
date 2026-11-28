import pathlib, sys, unittest, random
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/"code"))
from environment import World

class EnvironmentTests(unittest.TestCase):
    def test_capacity_and_savings(self):
        w=World()
        for expected in (85,70,65,65):
            w.harvest({a.name:7 for a in w.agents if a.active},random.Random(1))
            w.settle()
            self.assertEqual(w.capacity,expected)
        self.assertEqual(w.completed,4)
    def test_starvation(self):
        w=World()
        w.harvest({a.name:0 for a in w.agents},random.Random(1))
        w.settle()
        self.assertTrue(w.done())
        self.assertTrue(all(a.exit_reason=="poverty" for a in w.agents))
    def test_resource_conservation(self):
        w=World()
        event=w.harvest({a.name:30 for a in w.agents},random.Random(1))
        self.assertEqual(sum(event["catches"].values())+w.stock,100)
