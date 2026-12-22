import unittest,tempfile,wave,json
from pathlib import Path
from studio import parse, prepare,split_style
from episode import build,write

class StudioTests(unittest.TestCase):
    def test_parse(self):
        rows=parse("# 3\nА [sad]: Время 09:30.\nB: Hello.")
        self.assertEqual(rows[0]['scene'],3)
        self.assertEqual(rows[0]['text'],'Время 09:30.')
        self.assertEqual(rows[0]['emotion'],'sad')
        self.assertEqual(rows[1]['emotion'],'auto')

    def test_bad(self):
        for text in ('','# 1','Bob [oops]: Hey','A: ','No delimiter'):
            with self.assertRaises(ValueError):parse(text)

    def test_voices(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'run'
            cmd=prepare(parse('A: Hello'),'sapi',{'A':{'voice':'Zira'}},{},p)
            self.assertEqual(json.loads((p/'script.json').read_text())[0]['voice'],'Zira')
            self.assertEqual(cmd[-1],'sapi')
            with self.assertRaises(FileExistsError):prepare(parse('A: X'),'sapi',{},{},p)

    def test_missing_ref(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):prepare(parse('A: Hello'),'qwen',{},{},Path(tmp)/'run')

    def test_stems(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);out=root/'out'
            rows=parse('A: Hello\nB: Hey\nA: Hi')
            for r in rows:
                r.update(file='one.wav',pause_ms=10)
            write(root/'one.wav',bytes([3,0])*80,8000)
            build(rows,root,out)
            def samples(s):
                with wave.open(str(out/s)) as f:return f.readframes(f.getnframes())
            a,b=samples('role_001.wav'),samples('role_002.wav')
            self.assertEqual(len(a),len(b))
            self.assertFalse(any(a[320:480]))
            self.assertFalse(any(b[:320]))
            self.assertEqual(bytes(x+y for x,y in zip(a,b)),samples('episode.wav'))
