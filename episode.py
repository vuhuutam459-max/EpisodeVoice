"""Build a dialogue stem, scene stems and a timed cue sheet. Python 3.10+."""
import argparse, json, subprocess, wave, os
from pathlib import Path

def stamp(n, rate):
    ms=round(n*1000/rate)
    return f'{ms//3600000:02}:{ms//60000%60:02}:{ms//1000%60:02},{ms%1000:03}'

def safe(root,name):
    p=(root/name).resolve()
    if not p.is_relative_to(root.resolve()) or p.suffix.lower()!='.wav':
        raise ValueError('Expected a WAV inside the takes folder')
    return p

def write(path,pcm,rate):
    with wave.open(str(path),'wb') as f:
        f.setparams((1,2,rate,0,'NONE','NONE'))
        f.writeframes(pcm)

def validate(rows):
    if not isinstance(rows,list) or not rows:raise ValueError('Expected a nonempty array')
    ids=set()
    for row in rows:
        for k in ('id','scene'):
            if type(row.get(k))!=int or row[k]<0:raise ValueError('Invalid '+k)
        if row['id'] in ids:raise ValueError('Duplicate id')
        ids.add(row['id'])
        for k in ('role','text'):
            if not isinstance(row.get(k),str) or not row[k].strip():raise ValueError('Missing '+k)
        if not 0<=row.get('pause_ms',300)<=30000:raise ValueError('Invalid pause')
        if row.get('choice') is not None:raise ValueError('Select a single branch before mixing')
        if not -10<=row.get('rate',0)<=10:raise ValueError('Invalid rate')

def build(rows,root,dest):
    validate(rows)
    tracks=[];hz=None
    for row in rows:
        path=safe(root,row['file'])
        with wave.open(str(path),'rb') as f:
            hz=hz or f.getframerate()
            if (f.getnchannels(),f.getsampwidth(),f.getframerate())!=(1,2,hz):
                raise ValueError('Use mono PCM16 WAV at one sample rate: '+path.name)
            pcm=f.readframes(f.getnframes())
            if not pcm or len(pcm)!=2*f.getnframes() or not any(pcm):raise ValueError('Empty or truncated: '+path.name)
            tracks.append((row,pcm))
    dest.mkdir(parents=True,exist_ok=False)
    timeline=[];srt=[];mix=bytearray();stems={}
    for idx,(r,pcm) in enumerate(tracks,1):
        start=len(mix)//2
        mix.extend(pcm)
        end=len(mix)//2
        silence=bytes(2*round(hz*r.get('pause_ms',300)/1000)) if idx<len(rows) else b''
        stems.setdefault(r['scene'],bytearray()).extend(pcm+silence)
        mix.extend(silence)
        timeline.append(dict(id=r['id'],scene=r['scene'],role=r['role'],start_sample=start,end_sample=end))
        srt.append(f"{idx}\n{stamp(start,hz)} --> {stamp(end,hz)}\n{r['role']}: {' '.join(r['text'].split())}\n")
    write(dest/'episode.wav',mix,hz)
    speakers={}
    for i,role in enumerate(dict.fromkeys(item['role'] for item in timeline),1):
        name=f'role_{i:03}.wav'
        speakers[name]=role
        with wave.open(str(dest/name),'wb') as stream:
            stream.setparams((1,2,hz,0,'NONE','NONE'))
            for (row,pcm),entry in zip(tracks,timeline):
                if row['role']!=role:continue
                stream.writeframesraw(bytes((entry['start_sample']-stream.tell())*2))
                stream.writeframesraw(pcm)
            stream.writeframesraw(bytes(len(mix)-stream.tell()*2))
    for i,pcm in stems.items():write(dest/f'scene_{i:03}.wav',pcm,hz)
    (dest/'dialogue.srt').write_text('\n'.join(srt),encoding='utf-8-sig')
    (dest/'timeline.json').write_text(json.dumps(dict(sample_rate=hz,role_tracks=speakers,lines=timeline),ensure_ascii=False,indent=2),encoding='utf-8')
    print(len(rows),'lines,',len(stems),'scenes,',round(len(mix)/(2*hz),2),'seconds')

def choose(rows,args):
    choices={}
    for pair in args:
        key,sep,val=pair.partition('=')
        if not sep or not key or not val or key in choices:raise ValueError('Use one --pick group=option per branch')
        choices[key]=val
    seen=set();picked=set();result=[]
    for r in rows:
        if r.get('choice') is None:
            result.append(r);continue
        group=str(r.get('group',r['scene']))
        option=str(r['choice'])
        if (group,option) in seen:raise ValueError('Duplicate option in '+group)
        seen.add((group,option))
        if group not in choices:raise ValueError('Missing --pick '+group+'=option')
        if choices[group]==option:
            picked.add(group);result.append(dict(r,choice=None))
    if picked!=set(choices):raise ValueError('Unknown choice or group')
    return result

def main():
    p=argparse.ArgumentParser()
    p.add_argument('script',type=Path)
    p.add_argument('output',type=Path)
    p.add_argument('--pick',action='append',default=[],metavar='group=option')
    p.add_argument('--takes',type=Path,help='Use existing WAVs instead of Windows desktop voices')
    p.add_argument('--engine',choices=['qwen','fish','sapi'])
    p.add_argument('--cast',type=Path)
    a=p.parse_args()
    if a.engine and a.takes:p.error('Use --takes or --engine')
    if a.engine in ('qwen','fish') and not a.cast:p.error('Neural synthesis needs --cast')
    if a.cast and a.engine not in ('qwen','fish'):p.error('--cast needs --engine qwen or fish')
    rows=json.loads(a.script.read_text(encoding='utf-8-sig'))
    rows=choose(rows,a.pick)
    validate(rows)
    if a.output.exists():p.error('Output already exists. Choose a new folder.')
    root=a.takes
    if a.engine in ('qwen','fish'):
        from direction import generate
        root=a.output.with_name(a.output.name+'_takes')
        rows=generate(rows,a.cast,a.engine,root)
    elif root is None:
        if os.name!='nt':p.error('Use --takes outside Windows')
        root=a.output.with_name(a.output.name+'_takes')
        root.mkdir(parents=True,exist_ok=False)
        for row in rows:row['file']=f"take_{row['id']:04}.wav"
        job=root/'takes.json'
        job.write_text(json.dumps(rows,ensure_ascii=False),encoding='utf-8-sig')
        subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-File',str(Path(__file__).with_name('speak.ps1')),str(job.resolve())],check=True)
    build(rows,root,a.output)
if __name__=='__main__':main()
