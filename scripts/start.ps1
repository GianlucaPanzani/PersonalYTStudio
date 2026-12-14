param([string]$Root, [string]$CacheBase, [string]$WhisperModel, [switch]$Doctor)
. "$PSScriptRoot\windows.ps1"

if ([string]::IsNullOrWhiteSpace($Root) -or $args.Count) {
    [Console]::Error.WriteLine('Uso: start.ps1 "E:\Video\YT" [-CacheBase CARTELLA] [-WhisperModel FILE] [-Doctor]')
    exit 2
}
$command = if ($Doctor) { 'doctor' } else { 'serve' }
if (!$WhisperModel) { $WhisperModel = Get-StudioModel }
$options = @('-m', 'studio', $command, '--root', $Root, '--whisper-model', $WhisperModel)
if ($CacheBase) { $options += @('--cache-base', $CacheBase) }
$original = $env:PATH
try {
    $env:PATH = Get-StudioPath
    Invoke-StudioPython @options
} finally {
    $env:PATH = $original
}
