"""Reusable cast, delivery hints and audio takes. No model import during planning."""
import json, re, hashlib
from pathlib import Path

STYLES={'neutral':(1.,1.,300),'urgent':(1.04,1.07,140),'soft':(.973,.85,510),
        'curious':(1.018,1.,370),'sad':(.955,.86,650),'happy':(1.03,1.04,240)}
def infer(text):
    t=text.casefold().strip()
    if re.search(r'\b(срочно|беги|стой|опасность|тревога|немедленно|help|run|stop|danger)\b',t):return 'urgent'
    if re.search(r'\b(погиб|грустно|горе|потеряли|умер|dead|died|grief)\b',t):return 'sad'
    if re.search(r'\b(тихо|тише|шёпотом|спи|hush|whisper|sleep)\b',t):return 'soft'
    if t.endswith('?'):return 'curious'
    if re.search(r'\b(ура|счастье|радость|победа|hooray|wonderful)\b',t):return 'happy'
    if t.endswith('!'):return 'urgent'
    return 'neutral'

def read(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def save(p,data):p.write_text(json.dumps(data,indent=2,ensure_ascii=False),encoding='utf-8')

def plan(rows,cast,engine):
    cfg=read(cast);bank=cfg['voices'];base=cast.resolve().parent
    opts=dict(cfg.get(engine,{}))
    for field in ('model_dir','comfy_root'):
        if field in opts:opts[field]=str((base/opts[field]).resolve())
    voices={};result=[]
    for row in rows:
        role=row['role']
        if role not in bank:raise ValueError('No voice assigned: '+role)
        if role not in voices:
            v=dict(bank[role])
            if not str(v['transcript']).strip():raise ValueError('Empty reference transcript')
            ref=(base/v['reference']).resolve(strict=True)
            if ref.suffix.lower()!='.wav':raise ValueError('Voice reference must be WAV')
            digest=hashlib.sha256(ref.read_bytes()).hexdigest()
            if v.get('sha256',digest)!=digest:raise ValueError('Voice reference changed: '+role)
            v.update(reference=str(ref),sha256=digest)
            voices[role]=v
        v=voices[role]
        emotion=row.get('emotion','auto')
        if emotion=='auto':emotion=infer(row['text'])
        if emotion not in STYLES:raise ValueError('Unknown emotion: '+str(emotion))
        speed,gain,pause=STYLES[emotion]
        result.append(dict(row,profile=v,emotion=emotion,seed=int(v.get('seed',71))+row['id'],
            file=f"take_{row['id']:04}.wav",pause_ms=row.get('pause_ms',pause),
            delivery=dict(speed=speed,gain=gain)))
    return result,opts

def generate(rows,cast,engine,folder):
    lines,options=plan(rows,cast,engine)
    if engine=='qwen':from qwen_local import render
    elif engine=='fish':from fish_local import render
    else:raise ValueError('Unknown engine')
    folder.mkdir(parents=True,exist_ok=False)
    manifest=[dict({k:v for k,v in r.items() if k!='profile'},voice_sha256=r['profile']['sha256'],engine=engine) for r in lines]
    save(folder/'takes.json',manifest)
    render(lines,folder,options)
    return manifest
