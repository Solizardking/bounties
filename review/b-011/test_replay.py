import importlib.util, pathlib, unittest
spec=importlib.util.spec_from_file_location("replay",pathlib.Path(__file__).with_name("replay.py"))
r=importlib.util.module_from_spec(spec);spec.loader.exec_module(r)
class Audit(unittest.TestCase):
    def test_inventory(self):
        lines=["'"+n+"' depends on axioms: [propext, Classical.choice, Quot.sound]" for n in sorted(r.EXPECTED)]
        self.assertEqual(set(r.audit(["\n".join(lines)])),r.EXPECTED)
        for bad in [lines[:-1],lines+[lines[0]], [x.replace("propext","sorryAx") for x in lines]]:
            with self.assertRaises(ValueError): r.audit(["\n".join(bad)])
    def test_hash(self):
        self.assertEqual(r.sha(b"abc"),"ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad")
if __name__=="__main__": unittest.main()
