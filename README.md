![EpisodeVoice](assets/episodevoice.jpg)

# EpisodeVoice
**0.3.0 alpha · Windows desktop · Python 3.10+** · [Русская инструкция](README.ru.md)

Write a scene, assign a voice to each character, and export time-aligned WAVs for your editor. Use system voices for a quick rehearsal, then replace the dialogue with recorded takes or render with your local Qwen3-TTS or Fish Audio setup.

**[Watch The Lighthouse · 0:30](https://github.com/vuhuutam459-max/EpisodeVoice/releases/download/v0.3.0-alpha/EpisodeVoice-Demo.mp4)**  ·  **[Windows setup & walkthrough · 1:37](https://github.com/vuhuutam459-max/EpisodeVoice/releases/download/v0.3.0-alpha/EpisodeVoice-Guide.mp4)**

Both MP4s include English and Russian subtitle tracks. The voices are synthetic. For separate SRT files, see the [release assets](https://github.com/vuhuutam459-max/EpisodeVoice/releases/tag/v0.3.0-alpha).

> **Use at your own risk.** EpisodeVoice is provided as is, without warranty under the [MIT License](LICENSE). You are responsible for the material you use and what you create and share. Obtain permission for voices, recordings and scripts. Check model licenses before publishing or selling your work. Do not impersonate others or mislead listeners.

## A note from EpisodeVoice

How would Grace reply if Jack whispered instead of shouting? When I try a different take, I want to hear the whole conversation. With the WAV workflow, I can swap one recording, rebuild the scene and listen back. Each character gets a separate track that starts at the same point in the edit.

> ⭐ If EpisodeVoice helped you bring a scene to life, please **star this repository** and [share it](https://github.com/vuhuutam459-max/EpisodeVoice) with a voice actor, game developer or audio drama creator who could use it.

## Render your first scene

With Python and Tk installed, run **Start.cmd** or **python studio.py** from the extracted folder. Run **Install.cmd** once to add WAV drag and drop in a local virtual environment. This downloads tkinterdnd2 from PyPI. The file picker works without it. No model weights are downloaded.

1. Choose EN at the top right. Keep the preloaded script or open a UTF-8 text file. Each line uses the form below.
2. Choose Windows SAPI. After changing character names, click Refresh roles (↻ Roles). Select an installed voice for each role.
3. Click Render episode, then Play or Folder. Each run gets a new folder.

~~~text
# 1
Grace: Jack, can you see the lighthouse?
Jack [urgent]: Wait! There's a light on the rocks.
# 2
Grace [soft]: That's me. I'm waving.
~~~

For Qwen or Fish, select the corresponding backend, verify the detected model directory and Python executable, and drop a single-speaker WAV on the reference field for each role. Type the exact spoken words. The mood menu edits the current script line. The WAV backend expects take_0001.wav, take_0002.wav and so on in script order. See [Fish setup](FISH.md) and [MetaHuman export](METAHUMAN.md). Branch choices and MetaHuman export are CLI features.

Save a local .evproject to keep the script and role assignments. It stores reference paths, not audio. Reopen it to continue a series. The model directory and Python executable are detected independently. Review executable paths before rendering. Use trusted environments and authorized voices only.

### Output under mix/

| File | Purpose |
|---|---|
| episode.wav | Dialogue mix |
| role_001.wav, … | Full-duration stems aligned to time zero |
| scene_001.wav, … | Separate scenes |
| dialogue.srt | Speaker-labelled subtitles |
| timeline.json | Sample positions and role-to-file mapping |

Start with short episodes. Mixing uses memory and each speaker track takes as much disk space as the full mix. No voices, model weights, Unreal assets or private projects are distributed. The MIT license covers the code in this repository. Check separate model, plugin and recording terms before use. This is an alpha release.

## CLI · neural voices

1. Copy cast.example.json to a private folder as cast.json. Replace paths and transcripts. Each role needs an authorized reference recording of one speaker and an accurate transcript. Keep a single cast file across episodes.
2. Run **python lock_cast.py cast.json** to pin the WAV checksums. Use cast.lock.json as the cast for later runs. Changing the reference file now fails before synthesis. Editing the transcript, seed or model can still change the voice. Save a new cast version for intentional changes.
3. In an environment containing the chosen backend, run one of:

    python episode.py radio.json radio01 --engine qwen --cast cast.lock.json

    python episode.py radio.json radio02 --engine fish --cast cast.lock.json

The cast can live outside the repository. Use absolute paths or paths relative to that file. No voice samples, weights or private transcripts are bundled. Qwen requires a local Qwen3-TTS 12Hz 1.7B Base model directory and its tokenizer. Tested with qwen-tts 0.1.1, PyTorch 2.11.0 CUDA 12.8 and soundfile 0.14.0 on Windows. Use the interpreter of your installed TTS environment. For Fish see [FISH.md](FISH.md). Backends run independently. Do not load models or plugins from untrusted sources.

## Direction

Each line can set emotion to auto, neutral, soft, sad, urgent, happy or curious. By default, Russian and English keywords and punctuation select a style. Explicit emotion and pause_ms override automatic choices. Fish receives an English cue. Qwen Base uses small speed, pitch and gain changes after synthesis, not fine-grained acting control. Both use the same role references. Timbre may vary across takes, especially between models. SAPI and imported WAVs retain their original behavior.

## Facial animation

See [METAHUMAN.md](METAHUMAN.md). For a complete episode, use metahuman_batch.py instead of metahuman.py, set EV_TAKES to the generated radio01_takes folder and EV_FOLDER to a new Unreal asset path like /Game/Dialogue/Episode01. EV_FACE controls optional AnimSequence export. The batch script reads takes.json and applies a mood per take. It does not place clips into Sequencer. Use timeline.json for placement. A failed job can leave partial assets. Inspect logs and use a fresh output path on retry.

## Русский старт

Для озвучки эпизода создайте свой файл ролей по образцу cast.example.json. Файл radio.json содержит три демонстрационные реплики. Команда lock_cast.py фиксирует контрольные суммы голосовых образцов. Для следующей серии используйте тот же файл ролей и новый каталог вывода. Исходные голоса, модели и программы для синтеза устанавливаются отдельно. Не добавляйте записи, приватные сценарии или готовые дубли в публичный репозиторий.

## Try it

Python 3.10+. On Windows with Windows PowerShell and SAPI desktop voices, run:

    python episode.py sample.json demo

This bilingual sample uses the Windows voice IDs Irina and Zira. Replace the voice names with installed SAPI voices on your system. To list them in Windows PowerShell:

    (New-Object -ComObject SAPI.SpVoice).GetVoices() | ForEach-Object { $_.GetDescription() }

If script execution is restricted, use the recorded takes mode. No changes to Windows security settings are required.

## Recorded takes on Windows, macOS or Linux

Put one mono 16-bit PCM WAV per line in takes/. Use the same sample rate throughout. Supply your own recordings or files from a separate speech engine. No neural model or voice samples are distributed here.

    python episode.py branching.json editA --takes takes --pick reply=1
    python episode.py branching.json editB --takes takes --pick reply=2

The example expects call.wav, yes.wav and no.wav. Only selected replies need recordings. You can also drop --takes to synthesize the lines on Windows. Always choose a new output directory. For retakes, edit a copy of the generated *_takes/takes.json, replace the affected WAV and rebuild using --takes.

## Script format

A UTF-8 JSON array in playback order. Each entry needs a unique nonnegative integer id, a nonnegative integer scene, role and text. Optional fields include pause_ms (default 300), rate (integer from -10 to 10), voice (desktop name substring), file (path relative to takes), choice and group. Without a group, the scene number identifies the choice. One row per option. Use one --pick group=option per choice. This selects alternate lines, not entire narrative graphs.

Keep scene rows contiguous for editing. Scene WAVs include trailing pauses at cuts. The timeline uses zero-based start_sample and exclusive end_sample, excluding pauses. Build in memory for short episodes. No music, phoneme alignment or automatic loudness balancing is included.

    python -m unittest -v

Before sharing recordings, confirm permission to use the voices, source material and outputs of your chosen speech engine.
