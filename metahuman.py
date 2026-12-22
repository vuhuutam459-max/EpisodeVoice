"""EpisodeVoice | Run via UnrealEditor-Cmd -run=pythonscript with EV_WAV set."""
import os
import re
from pathlib import Path
import unreal as ue


def solve(wav, folder='/Game/EpisodeVoice', mood='AUTO_DETECT', mouth_only=False, skeleton=None):
    source = Path(wav).resolve(strict=True)
    if source.suffix.lower() != '.wav' or not source.is_file():
        raise ValueError('Expected a local WAV')
    if not re.fullmatch(r'/Game(?:/[A-Za-z0-9_]+)+', folder):
        raise ValueError('Use a folder below /Game with letters, numbers and underscores.')
    name = re.sub('[^a-zA-Z0-9_]', '_', source.stem)
    audio, perf, anim = ['EV_' + name + suffix for suffix in ('_Audio', '_Performance', '_Face')]
    lib = ue.EditorAssetLibrary
    for part in (audio, perf, anim):
        if lib.does_asset_exist(folder + '/' + part):
            raise FileExistsError(folder + '/' + part)
    key = mood.upper()
    if not hasattr(ue.AudioDrivenAnimationMood, key):
        key = {'HAPPY':'HAPPINESS','SAD':'SADNESS','AUTO':'AUTO_DETECT'}.get(key,key)
    emotion = getattr(ue.AudioDrivenAnimationMood, key, None)
    if emotion is None:
        raise ValueError('Unsupported mood')
    target = ue.load_asset(skeleton) if skeleton else None
    if skeleton and not isinstance(target, (ue.Skeleton, ue.SkeletalMesh)):
        raise ValueError('Invalid face skeleton or skeletal mesh')
    tools = ue.AssetToolsHelpers.get_asset_tools()
    task = ue.AssetImportTask()
    for key,value in dict(filename=str(source),destination_path=folder,destination_name=audio,
                          automated=True,replace_existing=False,save=True).items():
        task.set_editor_property(key, value)
    tools.import_asset_tasks([task])
    sounds = [a for a in task.get_objects() if isinstance(a, ue.SoundWave)]
    if len(sounds) != 1:
        raise RuntimeError('Expected one imported SoundWave')
    asset = tools.create_asset(perf,folder,ue.MetaHumanPerformance,ue.MetaHumanPerformanceFactoryNew())
    asset.set_editor_property('input_type',ue.DataInputType.AUDIO)
    asset.set_editor_property('audio',sounds[0])
    controls = ue.AudioDrivenAnimationOutputControls
    asset.set_editor_property('audio_driven_animation_output_controls',
                              controls.MOUTH_ONLY if mouth_only else controls.FULL_FACE)
    options = ue.AudioDrivenAnimationSolveOverrides()
    options.mood = emotion
    options.mood_intensity = 1.0
    asset.set_editor_property('audio_driven_animation_solve_overrides', options)
    asset.set_blocking_processing(True)
    status = asset.start_pipeline()
    if status != ue.StartPipelineErrorType.NONE:
        raise RuntimeError('Cannot start solve: '+str(status))
    frames=asset.get_number_of_processed_frames()
    if frames <= 0:
        raise RuntimeError('No processed frames')
    if not lib.save_loaded_asset(asset,False):
        raise RuntimeError('Could not save performance')
    ue.log(f'EV_SOLVED {frames} frames {asset.get_path_name()}')
    if target:
        export = ue.MetaHumanPerformanceExportAnimationSettings()
        export.show_export_dialog = False
        export.package_path = folder
        export.asset_name = anim
        export.target_skeleton_or_skeletal_mesh = target
        seq = ue.MetaHumanPerformanceExportUtils.export_animation_sequence(asset,export)
        if not seq or not lib.save_loaded_asset(seq,False):
            raise RuntimeError('Export failed after saving the performance')
        ue.log('EV_EXPORT '+seq.get_path_name())
    return asset


if __name__ == '__main__':
    solve(os.environ['EV_WAV'],os.getenv('EV_FOLDER','/Game/EpisodeVoice'),
          os.getenv('EV_MOOD','AUTO_DETECT'),os.getenv('EV_MOUTH_ONLY')=='1',
          os.getenv('EV_FACE'))
