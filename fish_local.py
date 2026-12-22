"""Local EpisodeVoice backend for ComfyUI-Drama3. Use a dedicated Python process."""
import importlib.util
from pathlib import Path
import re
import sys
import wave


def _load(root):
    base = root / 'custom_nodes' / 'ComfyUI-Drama3'
    if not (base / '__init__.py').is_file():
        raise FileNotFoundError('Expected ComfyUI-Drama3 under custom_nodes')
    sys.path.insert(0, str(root))
    spec = importlib.util.spec_from_file_location(
        '_episode_drama3', base / '__init__.py', submodule_search_locations=[str(base)])
    plugin = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = plugin
    spec.loader.exec_module(plugin)
    from _episode_drama3 import nodes
    from comfy_extras.nodes_audio import load
    return nodes, load


def _plan(lines, folder):
    jobs, roles, files = [], {}, set()
    for row in lines:
        role = row['role']
        profile = row['profile']
        ref = Path(profile['reference']).resolve(strict=True)
        transcript = profile['transcript'].strip()
        if not transcript or not ref.is_file():
            raise ValueError('A reference WAV and transcript are required for each role')
        key = (ref, transcript)
        if roles.setdefault(role, key) != key:
            raise ValueError('Multiple voice references for role: ' + role)
        name = row['file']
        if not re.fullmatch(r'[A-Za-z0-9_-]+\.wav', name) or name.lower() in files:
            raise ValueError('Expected unique simple .wav filenames')
        files.add(name.lower())
        if (folder / name).exists():
            raise FileExistsError(name)
        cue = (row.get('emotion') or '').strip()
        if cue and not re.fullmatch(r'[A-Za-z][A-Za-z ,_-]{0,79}', cue):
            raise ValueError('Use an English emotion label without brackets')
        text = ' '.join(row['text'].split())
        if not text or '<|' in text:
            raise ValueError('Empty text or reserved speaker markup')
        jobs.append((row['id'], folder / name, key, (f'[{cue}] ' if cue else '') + text))
    if not jobs:
        raise ValueError('No lines to render')
    return jobs


def render(lines, folder, config):
    """Write one mono PCM16 WAV per line. No service or endpoint required."""
    folder = Path(folder)
    jobs = _plan(lines, folder)
    seeds = {row['id']: int(row.get('seed', int(config.get('seed', 4387)) + int(row['id']))) for row in lines}
    root = Path(config['comfy_root']).resolve(strict=True)
    codec_name = config.get('codec', 'drama3_codec.safetensors')
    model_name = config.get('model', 'drama3_w4a8experts_bf16.safetensors')
    for name, subdir in [(codec_name, 'vae'), (model_name, 'diffusion_models')]:
        if not re.fullmatch(r'[\w.-]+\.safetensors', name):
            raise ValueError('Expected a local safetensors filename')
        path = root / 'models' / subdir / name
        if not path.is_file():
            raise FileNotFoundError(path)
    import torch
    import numpy as np
    nodes, load = _load(root)
    folder.mkdir(parents=True, exist_ok=True)
    with torch.inference_mode():
        codec = nodes.Drama3CodecLoader.execute(codec_name)[0]
        voices = {}
        for _, _, key, _ in jobs:
            if key not in voices:
                ref, transcript = key
                audio, rate = load(str(ref))
                payload = dict(waveform=audio.unsqueeze(0), sample_rate=rate)
                voices[key] = nodes.Drama3EncodeVoice.execute(codec, payload, transcript)[0]
        model = nodes.Drama3Loader.execute(model_name, experts='in RAM',
            expert_cache_gb=0, pin_experts=config.get('pin_experts', False))[0]
        takes = []
        for uid, path, key, prompt in jobs:
            print(f'Drama3: line {uid}', flush=True)
            result = nodes.Drama3Generate.execute(
                model=model, text='<|speaker:0|> ' + prompt, voices={'voice0': voices[key]},
                seed=seeds[uid] % (2**31),
                temperature=1.0, top_p=0.9, top_k=0, max_frames=0,
                split_long_text=False, speakers='one take per line', voice_guidance=0)[0]
            meta = result['lines']
            if len(meta) != 1 or meta[0]['speaker'] != 0:
                raise RuntimeError(f'Unexpected generated take for line {uid}')
            a, b = meta[0]['start'], meta[0]['end']
            if b - a < 3:
                raise RuntimeError(f'Short result for line {uid}')
            takes.append((path, result['codes'][:, a:b].cpu().contiguous()))
            del result
        del model
        torch.cuda.empty_cache()
        hz = None
        for path, codes in takes:
            decoded = nodes.Drama3Decode.execute(codec, dict(codes=codes, takes=[codes.shape[-1]]), True)[0]
            hz = hz or int(decoded['sample_rate'])
            x = decoded['waveform'][0].detach().cpu().float().numpy()
            if x.ndim == 2:
                x = x.mean(axis=0)
            if hz != decoded['sample_rate'] or x.ndim != 1 or x.size < hz * .1 or not np.isfinite(x).all():
                raise ValueError('Invalid audio for ' + path.name)
            peak = float(np.max(np.abs(x)))
            if peak < .001:
                raise ValueError('Silent audio for ' + path.name)
            pcm = (x * min(1., .98 / peak) * 32767).astype('<i2')
            with path.open('xb') as fp, wave.open(fp, 'wb') as stream:
                stream.setparams((1, 2, hz, 0, 'NONE', 'NONE'))
                stream.writeframes(pcm.tobytes())
