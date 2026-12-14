. "$PSScriptRoot\windows.ps1"
Write-Output "Windows $([Environment]::OSVersion.Version) - $env:PROCESSOR_ARCHITECTURE"
$drive = [IO.DriveInfo]::new([IO.Path]::GetPathRoot($Project))
Write-Output "Progetto su $($drive.DriveFormat), spazio libero $([math]::Round($drive.AvailableFreeSpace / 1GB, 1)) GiB."
$python = Find-StudioPython
if ($python) {
    Write-Output "Python 3.12 x64 - $python"
} else {
    Write-Output 'Installa Python 3.12 x64 o usa setup.ps1 -Python FILE.'
}
$original = $env:PATH
try {
    $env:PATH = Get-StudioPath
    foreach ($tool in 'ffmpeg','ffprobe','whisper-cli','ollama') {
        $cmd = Get-Command "$tool.exe" -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1
        if (!$cmd) { Write-Output "$tool assente. Vedi scripts/README.md."; continue }
        Write-Output "$tool - $($cmd.Source)"
        if ($tool -in 'ffmpeg','ffprobe') { (& $cmd.Source -version)[0] }
    }
    $model = Get-StudioModel
    Write-Output "Whisper Small presente: $(Test-Path -LiteralPath $model -PathType Leaf)"
    Write-Output 'Per i due modelli servono circa 3 GB oltre allo spazio di lavoro.'
} finally {
    $env:PATH = $original
}
