param([string]$JobFile)
$ErrorActionPreference='Stop'
$voice=New-Object -ComObject SAPI.SpVoice
$voices=@($voice.GetVoices())
$lines=Get-Content -LiteralPath $JobFile -Encoding UTF8 -Raw | ConvertFrom-Json
foreach($r in $lines){
  if ($r.file -notmatch '^take_\d+\.wav$'){throw 'Invalid filename'}
  $token=$voices[0]
  if ($r.voice) {
    $token=$voices | Where-Object {$_.GetDescription().IndexOf([string]$r.voice,[StringComparison]::OrdinalIgnoreCase) -ge 0}|Select-Object -First 1
    if (!$token){throw "Voice unavailable: $($r.voice)"}
  }
  $voice.Voice=$token
  $voice.Rate=[int]$r.rate
  $stream=New-Object -ComObject SAPI.SpFileStream
  $stream.Format.Type=22
  $target=Join-Path (Split-Path -Parent $JobFile) $r.file
  if(Test-Path -LiteralPath $target){throw 'Take exists'}
  $stream.Open($target,3,$false)
  try {
    $voice.AllowAudioOutputFormatChangesOnNextSet=$false
    $voice.AudioOutputStream=$stream
    $null=$voice.Speak([string]$r.text,16)
  } finally {$stream.Close()}
}
