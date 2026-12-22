# Local Fish Audio Drama3

Use the Python interpreter of your existing ComfyUI installation. This adapter loads the ComfyUI-Drama3 Python nodes directly and does not require a running web server. Use only a trusted local installation. Its custom node package executes Python code.

Required paths relative to the ComfyUI directory:

- custom_nodes/ComfyUI-Drama3/__init__.py
- models/vae/drama3_codec.safetensors
- models/diffusion_models/drama3_w4a8experts_bf16.safetensors

The default model and codec together occupy roughly 26 GB of files. Experts are kept in system RAM, with pinning off by default. Use a CUDA-capable ComfyUI environment with sufficient free RAM and VRAM. This package does not install, download or include any models, voices or ComfyUI code.

Example cast.json (paths resolve relative to cast.json):

    {
      "fish": {"comfy_root": "../ComfyUI", "pin_experts": false},
      "voices": {
        "Operator": {
          "reference": "refs/operator.wav",
          "transcript": "This is station four speaking. Can you hear me?",
          "seed": 771
        }
      }
    }

Supply your own reference with permission and replace the transcript with the exact words spoken. Use only models and voice material licensed for your intended use. Keep reference audio and private cast profiles out of public repositories.

Example lines.json:

    [{"id": 1, "scene": 1, "role": "Operator", "text": "Welcome home!", "emotion": "happy"}]

Run from EpisodeVoice with the ComfyUI environment active:

    python episode.py lines.json preview --engine fish --cast cast.json

Use a new output name per run. Each line is synthesized separately with the role's encoded voice reference. Emotion labels are sent as bracketed prompts. Prosody and identity may vary, even with fixed seeds. Listen to all takes before release. The adapter decodes to mono 16-bit PCM WAV and checks for invalid or silent results. Use short utterances; this adapter does not segment long narration. To change compatible local weight filenames, set the optional fish.model and fish.codec fields.
