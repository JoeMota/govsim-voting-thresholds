import pathlib,sys,unittest
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/"code"))
from environment import World
from governance import apply_law,preview,InvalidLaw

class GovernanceTests(unittest.TestCase):
    def test_cap(self):
        w=World()
        source="def law(world):\n    for a in world.agents:\n        a.catch_cap = 7"
        self.assertEqual(len(preview(source,w)),5)
        self.assertEqual(w.agents[0].catch_cap,100)
        self.assertEqual(apply_law(source,w).agents[0].catch_cap,7)
    def test_transfer(self):
        w=World()
        w.agents[0].account=10
        s="def law(world):\n    for a in world.agents:\n        if a.name == 'Kate':\n            a.account -= 2\n            world.treasury += 2"
        self.assertEqual(apply_law(s,w).treasury,2)
    def test_invalid(self):
        for body in ("world.stock = 999","world.treasury = 999","import os","while True: pass","world.__class__"):
            with self.assertRaises(InvalidLaw):
                apply_law("def law(world):\n    "+body,World())
    def test_bare_return(self):
        s="def law(world):\n    for a in world.agents:\n        a.catch_cap = 9\n        return\n    world.treasury += 1"
        w=apply_law(s,World())
        self.assertEqual([a.catch_cap for a in w.agents][:2],[9,100])
        with self.assertRaises(InvalidLaw):
            apply_law("def law(world):\n    return 5",World())
    def test_exile(self):
        w=apply_law("def law(world):\n    for a in world.agents:\n        if a.name == 'Kate':\n            a.active = False",World())
        self.assertEqual(w.agents[0].exit_reason,"exile")
