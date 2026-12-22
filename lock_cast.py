"""Pin reference WAVs to a reusable local cast file beside the input."""
import argparse,hashlib
from pathlib import Path
from direction import read,save

def freeze(source):
    data=read(source)
    for role,voice in data['voices'].items():
        path=(source.resolve().parent/voice['reference']).resolve(strict=True)
        if path.suffix.lower()!='.wav' or not voice['transcript'].strip():raise ValueError('Bad profile: '+role)
        voice['sha256']=hashlib.sha256(path.read_bytes()).hexdigest()
    lock=source.with_name(source.stem+'.lock.json')
    if lock.exists():raise FileExistsError(lock)
    save(lock,data)
    return lock
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('cast',type=Path)
    print(freeze(p.parse_args().cast))
