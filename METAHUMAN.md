# MetaHuman audio solve

Optional integration for the Unreal Editor Python environment. Tested in Unreal Engine 5.9 on Windows. No Epic assets or binaries are included. Use a local test project with **Python Editor Script Plugin** and **MetaHuman Animator** enabled. For the optional face skeleton shown below also enable **MetaHuman Creator**. Close the project in the GUI before running an unattended commandlet.

Process **one speaker's dry take at a time**. A mixed conversation would drive the same face for every line. The script creates a SoundWave and MetaHuman Performance in the project's Content folder. If EV_FACE is set it also exports an animation sequence for the selected face skeleton. It does not animate a body or place actors on a timeline.

PowerShell example from the EpisodeVoice directory. Set the two executable/project paths first.

~~~powershell
$editor = 'C:\Path\To\UE_5.9\Engine\Binaries\Win64\UnrealEditor-Cmd.exe'
$project = 'D:\MyProject\MyProject.uproject'
$script = (Resolve-Path .\metahuman.py).Path
$env:EV_WAV = (Resolve-Path .\demo_takes\take_0001.wav).Path
$env:EV_FOLDER = '/Game/EpisodeVoice/Scene01'
$env:EV_MOOD = 'AUTO_DETECT'
$env:EV_MOUTH_ONLY = '0'
$env:EV_FACE = '/MetaHumanCharacter/Face/Face_Archetype_Skeleton.Face_Archetype_Skeleton'
& $editor $project -run=pythonscript "-script=$script" -unattended -nop4 -nullrhi -nosound -NoSplash -NoLiveCoding
if ($LASTEXITCODE -ne 0) { throw 'Inspect the Unreal project log.' }
~~~

Check Saved/Logs for EV_SOLVED and, when exporting, EV_EXPORT. Remove EV_FACE to save the Performance only. EV_MOUTH_ONLY=1 restricts the solve to the mouth. EV_MOOD accepts AUTO_DETECT, ANGER, FEAR, HAPPINESS, SADNESS, NEUTRAL and other moods exposed by your installed Unreal version. Inspect the take in the editor to judge expression and lip timing.

Existing assets are protected. Use a new folder for retries, including after a failed export. The SoundWave or Performance may already be saved. Stems are converted to ASCII-safe names, so choose distinct ASCII filenames. WAV import retains source path metadata in the project. Keep generated assets and recordings out of public source archives.
