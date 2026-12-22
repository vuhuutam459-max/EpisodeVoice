"""Offline Qwen3-TTS Base adapter. No model downloads."""
from pathlib import Path
import os

def render(lines,folder,config):
    import numpy as np
    import soundfile as sf
    import torch
    os.environ['HF_HUB_OFFLINE']='1'
    os.environ['TRANSFORMERS_OFFLINE']='1'
    from qwen_tts import Qwen3TTSModel
    model_dir=Path(config['model_dir']).resolve(strict=True)
    device=config.get('device','cuda:0' if torch.cuda.is_available() else 'cpu')
    dtype=torch.bfloat16 if device.startswith('cuda') and torch.cuda.is_bf16_supported() else torch.float32
    model=Qwen3TTSModel.from_pretrained(str(model_dir),device_map=device,dtype=dtype,attn_implementation='sdpa')
    prompts={}
    with torch.inference_mode():
        for r in lines:
            v=r['profile']
            key=(v['reference'],v['transcript'])
            if key not in prompts:
                prompts[key]=model.create_voice_clone_prompt(ref_audio=key[0],ref_text=key[1])
            torch.manual_seed(r['seed'])
            samples,hz=model.generate_voice_clone(text=r['text'],language=v.get('language','Auto'),voice_clone_prompt=prompts[key],max_new_tokens=config.get('max_tokens',768))
            pcm=np.asarray(samples[0],dtype=np.float32).reshape(-1)
            if len(pcm)<hz//8 or not np.isfinite(pcm).all() or abs(pcm).max()<.0001:
                raise ValueError('Bad audio for line '+str(r['id']))
            # Base has no instruction channel. Keep prosody shifts small.
            speed=r['delivery']['speed']
            if speed!=1.0:
                pcm=np.interp(np.arange(0,len(pcm),speed),np.arange(len(pcm)),pcm)
            pcm=pcm*r['delivery']['gain']
            pcm=pcm/max(1.,abs(pcm).max()/.965)
            sf.write(str(folder/r['file']),pcm,hz,subtype='PCM_16')
            print('Qwen take',r['id'],round(len(pcm)/hz,2),'s',flush=True)
