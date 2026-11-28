import pathlib
import sys
import unittest
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "code"))
from voting import required_votes, ratify

class VotingTests(unittest.TestCase):
    def test_initial_thresholds(self):
        self.assertEqual([required_votes(a, 5) for a in ("40", "majority", "80")], [2,3,4])
    def test_active_thresholds(self):
        self.assertEqual([required_votes(a, 4) for a in ("40", "majority", "80")], [2,3,4])
        self.assertEqual(required_votes("majority", 2), 2)
    def test_ballots(self):
        active = list("abcde")
        ballots = dict(zip(active, [True,True,False,False,False]))
        self.assertTrue(ratify("40", active, ballots))
        self.assertFalse(ratify("majority", active, ballots))
        self.assertFalse(ratify("ungoverned", active, ballots))
    def test_invalid(self):
        with self.assertRaises(ValueError):
            ratify("40", ["a","b"], {"a":True})
        with self.assertRaises(ValueError):
            ratify("40", ["a"], {"a":"yes"})

if __name__ == "__main__":
    unittest.main()
