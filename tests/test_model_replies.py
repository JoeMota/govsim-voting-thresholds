import json,pathlib,sys,tempfile,unittest
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/"code"))
from experiment import run,extract_json,check,ModelFailure

REPLIES={"catch":7,"message":"Let's keep catches small.","summary":"Caps catch at seven.","yes":True,
         "code":"def law(world):\n    for a in world.agents:\n        a.catch_cap = 7"}

class FakeModel:
    """Scripted stand-in for a real model: first reply of each kind is malformed."""
    model="fake"; prices={"input":1.0,"output":2.0}
    def __init__(self,always_bad=False): self.seen=set(); self.always_bad=always_bad
    def config(self): return {"backend":"fake"}
    def chat(self,messages,seed,schema=None):
        field=next(iter(schema["properties"]))
        bad=self.always_bad or field not in self.seen
        self.seen.add(field)
        content="Sure! here you go" if bad else "```json\n"+json.dumps({field:REPLIES[field]})+"\n```"
        return {"content":content,"usage":{"prompt_tokens":100,"completion_tokens":10},"raw":{}}

class ReplyTests(unittest.TestCase):
    schema={"type":"object","properties":{"catch":{"type":"number","minimum":0,"maximum":100}},"required":["catch"]}
    def test_extract_and_check(self):
        self.assertEqual(check(extract_json('noise {"catch": 5} noise'),self.schema),{"catch":5})
        for bad in ('{"catch": 500}','{"catch": "5"}','{"other": 1}','[]'):
            with self.assertRaises(ValueError): check(extract_json(bad),self.schema)
    def test_retries_and_cost(self):
        with tempfile.TemporaryDirectory() as d:
            r=run("majority",0,FakeModel(),pathlib.Path(d),max_rounds=2)
            self.assertEqual(r["metrics"]["rounds"],2)
            self.assertEqual(r["usage"]["format_retries"],5)
            self.assertAlmostEqual(r["estimated_cost_usd"],r["usage"]["calls"]*120/1e6)
            self.assertGreater(r["metrics"]["passed_proposals"],0)
    def test_gives_up(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(ModelFailure): run("majority",0,FakeModel(True),pathlib.Path(d))
            self.assertTrue((pathlib.Path(d)/"majority-0.jsonl").exists())
