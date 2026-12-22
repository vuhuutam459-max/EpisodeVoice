"""Run inside UE beside metahuman.py. Use only local take manifests."""
import json, os, runpy, re
from pathlib import Path
solve=runpy.run_path(str(Path(__file__).with_name('metahuman.py')))['solve']
base=Path(os.environ['EV_TAKES']).resolve(strict=True)
folder=os.environ['EV_FOLDER']
moods={'sad':'SADNESS','happy':'HAPPINESS','curious':'SURPRISE','soft':'NEUTRAL','neutral':'NEUTRAL','urgent':'AUTO_DETECT'}
rows=json.loads((base/'takes.json').read_text(encoding='utf-8-sig'))
jobs=[];names=set()
for row in rows:
    name=row['file']
    if not re.fullmatch('take_[0-9]+[.]wav',name) or name in names:raise ValueError('Invalid or duplicate take')
    names.add(name)
    p=(base/name).resolve(strict=True)
    if p.parent!=base:raise ValueError('Outside takes folder')
    jobs.append((p,moods.get(row.get('emotion'),'AUTO_DETECT')))
for wav,mood in jobs:
    solve(wav,folder,mood,os.getenv('EV_MOUTH_ONLY')=='1',os.getenv('EV_FACE'))
