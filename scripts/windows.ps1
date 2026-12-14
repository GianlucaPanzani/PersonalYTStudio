# Funzioni condivise. Nessuna installazione o modifica permanente del PATH.
$ErrorActionPreference = 'Stop'
$Project = Split-Path -Parent $PSScriptRoot
$StudioPython = Join-Path $Project '.venv\Scripts\python.exe'
$ToolsCache = Join-Path $Project '.cache'

function Find-StudioPython {
    param([string]$Python)
    $probe = 'import sys,struct; print(sys.executable) if sys.version_info[:2]==(3,12) and struct.calcsize(''P'')==8 else sys.exit(2)'
    if ($Python) {
        $choices = @($Python)
    } else {
        $choices = @($StudioPython, (Join-Path $ToolsCache 'python\cpython-3.12-windows-x86_64-none\python.exe'),
                     'py.exe', 'python3.12.exe', 'python.exe')
    }
    foreach ($candidate in $choices) {
        $cmd = Get-Command $candidate -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1
        if (!$cmd) { continue }
        $options = @()
        if ($cmd.Name -eq 'py.exe') { $options = @('-3.12') }
        try {
            $found = & $cmd.Source @options -I -c $probe 2>$null
            if ($LASTEXITCODE -eq 0 -and $found) { return $found }
        } catch { continue }
    }
}

function Get-StudioModel {
    $base = $env:LOCALAPPDATA
    if (!$base) { $base = Join-Path $HOME 'AppData\Local' }
    $target = Join-Path $base 'YTStudio\Models\ggml-small.bin'
    $local = Join-Path $ToolsCache 'ggml-small.bin'
    if (!(Test-Path -LiteralPath $target) -and (Test-Path -LiteralPath $local -PathType Leaf)) {
        return $local
    }
    return $target
}

function Get-StudioPath {
    $dirs = @()
    $build = Get-ChildItem -LiteralPath (Join-Path $ToolsCache 'ffmpeg') -Directory -ErrorAction SilentlyContinue |
        Where-Object { Test-Path -LiteralPath (Join-Path $_.FullName 'bin\ffmpeg.exe') } |
        Select-Object -First 1
    if ($build) { $dirs += Join-Path $build.FullName 'bin' }
    foreach ($dir in 'whisper\Release','ollama') {
        $path = Join-Path $ToolsCache $dir
        if (Test-Path -LiteralPath $path -PathType Container) { $dirs += $path }
    }
    return (($dirs + $env:PATH) -join ';')
}

function Invoke-StudioPython {
    if (!(Test-Path -LiteralPath $StudioPython -PathType Leaf)) {
        [Console]::Error.WriteLine('Esegui prima scripts\setup.ps1.')
        exit 2
    }
    & $StudioPython -I @args
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
}
