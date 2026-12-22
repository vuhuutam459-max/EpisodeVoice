import unittest, tempfile, json, wave, sys
from unittest.mock import patch
from pathlib import Path
from direction import infer,plan,generate,read,save
from lock_cast import freeze
from episode import build,write,choose
import fish_local, qwen_local

class VoiceTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup);self.d=Path(tmp.name)
        self.ref=self.d/'ref.wav'
        write(self.ref,bytes([1,0])*4000,16000)
        self.cast=self.d/'cast.json'
        save(self.cast,{'qwen':{'model_dir':'base'},'fish':{'comfy_root':'ui'},
            'voices':{'Guide':{'reference':'ref.wav','transcript':'private example','seed':90}}})
        self.row=dict(id=1,role='Guide',scene=0,text='Тише.')
    def test_auto(self):
        for text,expected in [('Опасность!','urgent'),('Hush.','soft'),('Кто там?','curious'),('Ура!','happy'),('Горе.','sad'),('OK.','neutral')]:
            self.assertEqual(infer(text),expected)
    def test_override(self):
        a=plan([dict(self.row,emotion='neutral',pause_ms=0)],self.cast,'qwen')[0][0]
        self.assertEqual((a['emotion'],a['pause_ms']),('neutral',0))
    def test_unknown(self):
        for k in [dict(role='Unknown'),dict(emotion='strange')]:
            with self.assertRaises(ValueError):plan([dict(self.row,**k)],self.cast,'fish')
    def test_continuity(self):
        c=freeze(self.cast)
        a=plan([self.row],c,'qwen')[0][0]
        b=plan([dict(self.row,id=200,scene=5)],c,'fish')[0][0]
        self.assertEqual(a['profile'],b['profile'])
        self.assertEqual(a['seed'],91)
        self.ref.write_bytes(b'changed')
        with self.assertRaises(ValueError):plan([self.row],c,'qwen')
    def test_fish_plan(self):
        a=plan([self.row],self.cast,'fish')[0]
        self.assertEqual(fish_local._plan(a,self.d)[0][-1],'[soft] Тише.')
        for k in [dict(text='<|speaker:1|>'),dict(file='../x.wav'),dict(emotion='[invalid]')]:
            with self.assertRaises(ValueError):fish_local._plan([dict(a[0],**k)],self.d)
    def test_adapter_contract(self):
        for engine,mod in [('fish',fish_local),('qwen',qwen_local)]:
            folder=self.d/engine
            def adapter(lines,dest,opts):
                for x in lines:write(dest/x['file'],bytes([1,0])*4000,16000)
            with patch.object(mod,'render',side_effect=adapter):
                entries=generate([self.row],self.cast,engine,folder)
            self.assertNotIn('private example',(folder/'takes.json').read_text(encoding='utf8'))
            self.assertNotIn('profile',entries[0])
            build(entries,folder,folder/'out')
    def test_long_timeline(self):
        write(self.d/'x.wav',bytes([1,0])*441,44100)
        rows=[dict(self.row,id=i,scene=i//100,file='x.wav',pause_ms=7) for i in range(1000)]
        build(rows,self.d,self.d/'mix')
        report=read(self.d/'mix'/'timeline.json')
        self.assertEqual(report['lines'][-1]['end_sample'],1000*441+999*309)
    def test_bad_audio(self):
        for data,rate in [(bytes(120),16000),(bytes([1,0])*30,8000)]:
            write(self.d/'bad.wav',data,rate)
            with self.assertRaises(ValueError):build([dict(self.row,file='ref.wav'),dict(self.row,id=2,file='bad.wav')],self.d,self.d/'out')
if __name__=='__main__':unittest.main()
