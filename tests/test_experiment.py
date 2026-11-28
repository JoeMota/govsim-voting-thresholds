import pathlib,sys,tempfile,unittest
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/"code"))
from experiment import run
class RunnerTests(unittest.TestCase):
    def test_mock_pipeline(self):
        with tempfile.TemporaryDirectory() as folder:
            result=run("majority",0,None,pathlib.Path(folder),True)
            self.assertTrue(result["mock"])
            self.assertGreater(result["metrics"]["passed_proposals"],0)
            self.assertTrue((pathlib.Path(folder)/"majority-0.json").exists())
            with self.assertRaises(FileExistsError):
                run("majority",0,None,pathlib.Path(folder),True)
