import unittest, tempfile, json
from pathlib import Path
from episode import safe, build, choose, write, validate
class Tests(unittest.TestCase):
    def setUp(self):
        self.a=dict(id=1,scene=1,role='Operator',text='Hello',file='one.wav',pause_ms=100)
        self.b=dict(self.a,id=2,scene=2)
        self.choices=[dict(self.a,choice=1),dict(self.b,scene=1,choice=2)]
    def test_branch(self):
        self.assertEqual([r['id'] for r in choose(self.choices,['1=2'])],[2])
    def test_missing(self):
        with self.assertRaises(ValueError):choose(self.choices,[])
    def test_invalid(self):
        with self.assertRaises(ValueError):choose(self.choices,['1=3'])
    def test_duplicates(self):
        with self.assertRaises(ValueError):validate([self.a,self.a])
    def test_traversal(self):
        with self.assertRaises(ValueError):safe(Path('takes'),'../outside.wav')
    def test_timing(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);out=root/'out'
            write(root/'one.wav',bytes([1,0])*800,8000)
            build([self.a,self.b],root,out)
            meta=json.loads((out/'timeline.json').read_text(encoding='utf8'))
            self.assertEqual(meta['lines'][1]['start_sample'],1600)
            self.assertEqual(len(list(out.glob('scene_*.wav'))),2)
            with self.assertRaises(FileExistsError):build([self.a],root,out)
if __name__=='__main__':unittest.main()
